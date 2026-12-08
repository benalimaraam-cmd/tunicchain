"""Tests du flux temps réel SSE des anomalies (core/stream.py).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import json

import pytest
from asgiref.sync import async_to_sync
from django.test import AsyncClient

from core.models import AnomalyAndForecastEvent, CooperativeUnit, ResourceNodePlot, StakeholderUser

URL = "/api/v1/stream/anomalies/?once=1"


def _setup():
    owner = StakeholderUser.objects.create_user("ali", password="x", role="COOP_MEMBER", governorate="Sidi_Bouzid")
    other = StakeholderUser.objects.create_user("salah", password="x", role="COOP_MEMBER", governorate="Sidi_Bouzid")
    coop = CooperativeUnit.objects.create(name="GDA test", governorate="Sidi_Bouzid", daily_quota_limit=500)
    plot = ResourceNodePlot.objects.create(coop=coop, owner=owner, node_code="SBZ-PLOT-77", crop_or_sector_type="Olivier")
    AnomalyAndForecastEvent.objects.create(node=plot, anomaly_type="Fuite", severity="CRITICAL", isolation_forest_score=0.9)
    return owner, other


def _read(user=None):
    async def go():
        client = AsyncClient()
        if user is not None:
            await client.aforce_login(user)
        resp = await client.get(URL)
        body = ""
        if resp.status_code == 200:
            body = "".join([c.decode() async for c in resp.streaming_content])
        return resp, body
    return async_to_sync(go)()


@pytest.mark.django_db(transaction=True)
def test_stream_requires_authentication():
    _setup()
    resp, _ = _read()
    assert resp.status_code == 401


@pytest.mark.django_db(transaction=True)
def test_stream_pushes_visible_anomalies_as_sse_events():
    owner, other = _setup()
    resp, body = _read(owner)
    assert resp.status_code == 200
    assert resp["Content-Type"].startswith("text/event-stream")
    assert "event: anomaly" in body
    data = json.loads(body.split("data: ", 1)[1].split("\n", 1)[0])
    assert data["node_code"] == "SBZ-PLOT-77" and data["severity"] == "CRITICAL"
    # Un autre agriculteur ne reçoit pas l'anomalie de cette parcelle (même règle que REST).
    _, body_other = _read(other)
    assert "event: anomaly" not in body_other
