"""API GraphQL TunicChain : coopératives → parcelles → mesures et anomalies, sans problème N+1.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from collections import defaultdict
from datetime import datetime
from typing import List, Optional

import strawberry
from asgiref.sync import sync_to_async
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from strawberry.dataloader import DataLoader
from strawberry.django.views import AsyncGraphQLView

from .models import (
    StakeholderUser, CooperativeUnit, ResourceNodePlot,
    TelemetryReading, AnomalyAndForecastEvent,
)

Role = StakeholderUser.Role
SEES_EVERYTHING = (Role.NATIONAL_ADMIN, Role.AGENT_SERVICE)
LATEST_N = 10


# =========================================================
# 1. SÉCURITÉ : mêmes règles que l'API REST
# =========================================================

def visible_plots(user):
    queryset = ResourceNodePlot.objects.all()
    if user.role == Role.COOP_MEMBER:
        return queryset.filter(owner=user)
    if user.role == Role.REGIONAL_AUDITOR:
        return queryset.filter(coop__governorate=user.governorate)
    return queryset


def visible_cooperatives(user, governorate):
    queryset = CooperativeUnit.objects.all()
    if user.role not in SEES_EVERYTHING:
        queryset = queryset.filter(governorate=user.governorate)
    if governorate:
        queryset = queryset.filter(governorate=governorate)
    return list(queryset)


# =========================================================
# 2. DATALOADERS : une seule requête SQL par niveau
# =========================================================

def build_loaders(user):

    def plots_by_coop(coop_ids):
        grouped = defaultdict(list)
        for plot in visible_plots(user).filter(coop_id__in=coop_ids):
            grouped[plot.coop_id].append(plot)
        print(f"[DataLoader] parcelles : 1 requête SQL pour {len(coop_ids)} coopérative(s)")
        return [grouped[coop_id] for coop_id in coop_ids]

    def readings_by_plot(plot_ids):
        grouped = defaultdict(list)
        for reading in TelemetryReading.objects.filter(node_id__in=plot_ids).order_by("-timestamp"):
            if len(grouped[reading.node_id]) < LATEST_N:
                grouped[reading.node_id].append(reading)
        print(f"[DataLoader] mesures : 1 requête SQL pour {len(plot_ids)} parcelle(s)")
        return [grouped[plot_id] for plot_id in plot_ids]

    def anomalies_by_plot(plot_ids):
        grouped = defaultdict(list)
        for anomaly in AnomalyAndForecastEvent.objects.filter(node_id__in=plot_ids).order_by("-detected_at"):
            if len(grouped[anomaly.node_id]) < LATEST_N:
                grouped[anomaly.node_id].append(anomaly)
        print(f"[DataLoader] anomalies : 1 requête SQL pour {len(plot_ids)} parcelle(s)")
        return [grouped[plot_id] for plot_id in plot_ids]

    async def load_plots(keys):
        return await sync_to_async(plots_by_coop)(keys)

    async def load_readings(keys):
        return await sync_to_async(readings_by_plot)(keys)

    async def load_anomalies(keys):
        return await sync_to_async(anomalies_by_plot)(keys)

    return {
        "plots": DataLoader(load_fn=load_plots),
        "readings": DataLoader(load_fn=load_readings),
        "anomalies": DataLoader(load_fn=load_anomalies),
    }


# =========================================================
# 3. TYPES GRAPHQL : la « carte » de ce qu'on peut demander
# =========================================================

@strawberry.type
class TelemetryType:
    id: int
    metric_type: str
    value: float
    timestamp: datetime
    ingestion_protocol: str


@strawberry.type
class AnomalyType:
    id: int
    anomaly_type: str
    severity: str
    isolation_forest_score: float
    detected_at: datetime


@strawberry.type
class PlotType:
    id: int
    node_code: str
    crop_or_sector_type: str
    allocated_share_pct: float
    is_valve_or_dispatch_active: bool

    @strawberry.field(description="Les 10 dernières mesures de la parcelle")
    async def latest_readings(self, info: strawberry.Info) -> List[TelemetryType]:
        return await info.context["readings"].load(self.id)

    @strawberry.field(description="Les 10 dernières anomalies de la parcelle")
    async def latest_anomalies(self, info: strawberry.Info) -> List[AnomalyType]:
        return await info.context["anomalies"].load(self.id)


@strawberry.type
class CooperativeType:
    id: strawberry.ID
    name: str
    governorate: str
    daily_quota_limit: float

    @strawberry.field(description="Les parcelles de la coopérative visibles par l'utilisateur")
    async def nodes(self, info: strawberry.Info) -> List[PlotType]:
        return await info.context["plots"].load(self.id)


@strawberry.type
class Query:
    @strawberry.field(description="Les coopératives visibles selon le rôle")
    async def cooperatives(
        self, info: strawberry.Info, governorate: Optional[str] = None
    ) -> List[CooperativeType]:
        user = info.context["user"]
        if user is None:
            raise PermissionError("Authentification requise (badge JWT ou session admin).")
        return await sync_to_async(visible_cooperatives)(user, governorate)


schema = strawberry.Schema(query=Query)


# =========================================================
# 4. LA VUE : identifie l'utilisateur et prépare les DataLoaders
# =========================================================

def authenticate(request):
    try:
        result = JWTAuthentication().authenticate(request)
    except AuthenticationFailed:
        return None
    if result:
        return result[0]
    if request.user.is_authenticated:
        return request.user
    return None


class TunicChainGraphQLView(AsyncGraphQLView):
    async def get_context(self, request, response):
        user = await sync_to_async(authenticate)(request)
        return {"request": request, "user": user, **build_loaders(user)}