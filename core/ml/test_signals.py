"""Tests de l'intégration Django du ML (signal `telemetry_ingested`) — avec base de test.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest
from django.utils import timezone

from core.ml.signals import any_critical, telemetry_ingested
from core.ml.test_ml import _synthetic_long
from core.models import (
    AnomalyAndForecastEvent,
    CooperativeUnit,
    ResourceNodePlot,
    StakeholderUser,
    TelemetryReading,
)


def _ingest_day(with_anomaly: bool):
    owner = StakeholderUser.objects.create_user("farmer", password="x")
    coop = CooperativeUnit.objects.create(
        name="GDA test", governorate="Sidi_Bouzid", daily_quota_limit=500
    )
    node = ResourceNodePlot.objects.create(
        coop=coop, owner=owner, node_code="SBZ-TEST", crop_or_sector_type="Olivier"
    )
    df = _synthetic_long(with_anomaly=with_anomaly)
    tz = timezone.get_current_timezone()
    TelemetryReading.objects.bulk_create(
        TelemetryReading(
            node=node,
            timestamp=timezone.make_aware(row.timestamp.to_pydatetime(), tz),
            metric_type=row.metric_type,
            value=row.value,
        )
        for row in df.itertuples()
    )
    ts = TelemetryReading.objects.values_list("timestamp", flat=True)
    return {"SBZ-TEST": (min(ts), max(ts))}


@pytest.mark.django_db
def test_signal_persists_critical_event_on_leak_day():
    responses = telemetry_ingested.send(sender=None, windows=_ingest_day(with_anomaly=True))
    assert any_critical(responses) is True
    event = AnomalyAndForecastEvent.objects.get()
    assert event.severity == AnomalyAndForecastEvent.Severity.CRITICAL


@pytest.mark.django_db
def test_signal_stays_quiet_on_normal_day():
    responses = telemetry_ingested.send(sender=None, windows=_ingest_day(with_anomaly=False))
    assert any_critical(responses) is False
    assert AnomalyAndForecastEvent.objects.count() == 0
