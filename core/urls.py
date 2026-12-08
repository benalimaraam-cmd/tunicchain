"""core/urls.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterView, LoginView, MeView,
    CooperativeViewSet, ResourceNodePlotViewSet, TelemetryReadingViewSet,
    AnomalyViewSet, ZKReceiptViewSet,
)
from agent.views import DarjaIntentView
from .stream import anomaly_stream

router = DefaultRouter()
router.register("cooperatives", CooperativeViewSet, basename="cooperative")
router.register("plots", ResourceNodePlotViewSet, basename="plot")
router.register("telemetry", TelemetryReadingViewSet, basename="telemetry")
router.register("anomalies", AnomalyViewSet, basename="anomaly")
router.register("zk-receipts", ZKReceiptViewSet, basename="zk-receipt")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("v1/darja-intent/", DarjaIntentView.as_view(), name="darja-intent"),
    path("v1/stream/anomalies/", anomaly_stream, name="anomaly-stream"),
    path("v1/", include(router.urls)),
]