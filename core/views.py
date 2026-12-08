"""core/views.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from rest_framework import generics, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    StakeholderUser, CooperativeUnit, ResourceNodePlot, TelemetryReading,
    AnomalyAndForecastEvent, OnChainZKReceipt,
)
from .permissions import IsNationalAdmin, IsRegionalAuditor, IsAgentService
from .serializers import (
    RegisterSerializer, UserSerializer, TunicChainTokenSerializer,
    CooperativeUnitSerializer, ResourceNodePlotSerializer, TelemetryReadingSerializer,
    AnomalySerializer, ZKReceiptSerializer,
)

Role = StakeholderUser.Role
SEES_EVERYTHING = (Role.NATIONAL_ADMIN, Role.AGENT_SERVICE)


# =========================================================
# 1. AUTHENTIFICATION (déjà testé à l'étape 3)
# =========================================================

class RegisterView(generics.CreateAPIView):
    queryset = StakeholderUser.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(TokenObtainPairView):
    serializer_class = TunicChainTokenSerializer


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


# =========================================================
# 2. API REST MÉTIER (nouveau, étape 4)
# =========================================================

class CooperativeViewSet(viewsets.ModelViewSet):
    """Coopératives : tout le monde lit (selon son gouvernorat), seul l'admin national modifie."""
    serializer_class = CooperativeUnitSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsNationalAdmin()]

    def get_queryset(self):
        user = self.request.user
        queryset = CooperativeUnit.objects.all()
        if user.role not in SEES_EVERYTHING:
            queryset = queryset.filter(governorate=user.governorate)

        governorate = self.request.query_params.get("governorate")
        if governorate:
            queryset = queryset.filter(governorate=governorate)
        return queryset


class ResourceNodePlotViewSet(viewsets.ModelViewSet):
    """Parcelles : l'agriculteur voit les siennes, l'auditeur son gouvernorat, l'admin tout."""
    serializer_class = ResourceNodePlotSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsRegionalAuditor()]

    def get_queryset(self):
        user = self.request.user
        queryset = ResourceNodePlot.objects.select_related("coop", "owner")
        if user.role == Role.COOP_MEMBER:
            queryset = queryset.filter(owner=user)
        elif user.role == Role.REGIONAL_AUDITOR:
            queryset = queryset.filter(coop__governorate=user.governorate)

        coop_id = self.request.query_params.get("coop")
        if coop_id:
            queryset = queryset.filter(coop_id=coop_id)
        return queryset


class TelemetryReadingViewSet(viewsets.ModelViewSet):
    """Mesures : lecture selon le rôle ; envoi réservé à l'agent IA (et à l'admin)."""
    serializer_class = TelemetryReadingSerializer
    http_method_names = ["get", "post"]

    def get_permissions(self):
        if self.action == "create":
            return [IsAgentService()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = TelemetryReading.objects.select_related("node")
        if user.role == Role.COOP_MEMBER:
            queryset = queryset.filter(node__owner=user)
        elif user.role == Role.REGIONAL_AUDITOR:
            queryset = queryset.filter(node__coop__governorate=user.governorate)

        node_code = self.request.query_params.get("node_code")
        metric_type = self.request.query_params.get("metric_type")
        if node_code:
            queryset = queryset.filter(node__node_code=node_code)
        if metric_type:
            queryset = queryset.filter(metric_type=metric_type)
        return queryset

    def perform_create(self, serializer):
        serializer.save(ingestion_protocol=TelemetryReading.Protocol.REST)


class AnomalyViewSet(viewsets.ReadOnlyModelViewSet):
    """Anomalies : lecture seule (elles seront créées par le module ML en semaine 2)."""
    serializer_class = AnomalySerializer

    def get_queryset(self):
        user = self.request.user
        queryset = AnomalyAndForecastEvent.objects.select_related("node")
        if user.role == Role.COOP_MEMBER:
            queryset = queryset.filter(node__owner=user)
        elif user.role == Role.REGIONAL_AUDITOR:
            queryset = queryset.filter(node__coop__governorate=user.governorate)

        severity = self.request.query_params.get("severity")
        if severity:
            queryset = queryset.filter(severity=severity)
        return queryset


class ZKReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    """Reçus blockchain : lecture réservée aux auditeurs et à l'admin national."""
    serializer_class = ZKReceiptSerializer
    permission_classes = [IsRegionalAuditor]
    queryset = OnChainZKReceipt.objects.all()