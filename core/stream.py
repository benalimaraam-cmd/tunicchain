"""Flux temps réel SSE (Server-Sent Events) des anomalies, servi en ASGI par Daphne.

GET /api/v1/stream/anomalies/  ->  Content-Type: text/event-stream
Chaque anomalie visible par l'utilisateur est poussée sous la forme :
    id: <id>
    event: anomaly
    data: {"id": ..., "node_code": ..., "severity": "CRITICAL", ...}
Le serveur vérifie les nouvelles anomalies toutes les 2 secondes et envoie un battement
(« : keep-alive ») entre deux envois. Paramètres : `since=<id>` (reprise après une coupure,
comme l'en-tête Last-Event-ID) et `once=1` (envoie l'état courant puis ferme, utile aux tests).
Authentification : JWT (en-tête Authorization) ou session Django ; même filtrage par rôle que l'API REST.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import asyncio
import json

from asgiref.sync import sync_to_async
from django.http import JsonResponse, StreamingHttpResponse

from .models import AnomalyAndForecastEvent, StakeholderUser
from .schema import authenticate

Role = StakeholderUser.Role
POLL_SECONDS = 2.0


def visible_anomalies(user, after_id: int) -> list[dict]:
    """Anomalies postérieures à `after_id`, filtrées comme AnomalyViewSet."""
    qs = AnomalyAndForecastEvent.objects.select_related("node").filter(id__gt=after_id).order_by("id")
    if user.role == Role.COOP_MEMBER:
        qs = qs.filter(node__owner=user)
    elif user.role == Role.REGIONAL_AUDITOR:
        qs = qs.filter(node__coop__governorate=user.governorate)
    return [
        {"id": a.id, "node_code": a.node.node_code, "severity": a.severity, "anomaly_type": a.anomaly_type,
         "isolation_forest_score": a.isolation_forest_score, "forecasted_deficit_24h": a.forecasted_deficit_24h,
         "detected_at": a.detected_at.isoformat()}
        for a in qs[:100]
    ]


def format_event(anomaly: dict) -> str:
    """Encode une anomalie au format SSE."""
    return f"id: {anomaly['id']}\nevent: anomaly\ndata: {json.dumps(anomaly, ensure_ascii=False)}\n\n"


async def anomaly_stream(request):
    user = await sync_to_async(authenticate)(request)
    if user is None:
        return JsonResponse({"detail": "Authentification requise (JWT ou session)."}, status=401)
    start = request.GET.get("since") or request.headers.get("Last-Event-ID") or 0
    once = request.GET.get("once") == "1"

    async def events():
        last_id = int(start)
        yield ": flux des anomalies TunicChain\n\n"
        while True:
            for anomaly in await sync_to_async(visible_anomalies)(user, last_id):
                last_id = anomaly["id"]
                yield format_event(anomaly)
            if once:
                return
            yield ": keep-alive\n\n"
            await asyncio.sleep(POLL_SECONDS)

    response = StreamingHttpResponse(events(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
