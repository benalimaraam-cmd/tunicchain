"""Tests de POST /api/v1/darja-intent/ (déclenchement de l'agent par l'API REST).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest
from rest_framework.test import APIClient

from core.models import AgentLoopExecution, CooperativeUnit, ResourceNodePlot, StakeholderUser

Role = StakeholderUser.Role
URL = "/api/v1/darja-intent/"


@pytest.fixture
def plot(db):
    owner = StakeholderUser.objects.create_user("farmer", password="x", role=Role.COOP_MEMBER)
    coop = CooperativeUnit.objects.create(
        name="GDA Sidi Bouzid", governorate="Sidi_Bouzid", daily_quota_limit=500
    )
    return ResourceNodePlot.objects.create(
        coop=coop, owner=owner, node_code="SBZ-PLOT-01", crop_or_sector_type="Olivier"
    )


def _client(user=None):
    c = APIClient()
    if user is not None:
        c.force_authenticate(user)
    return c


def test_requires_authentication(plot):
    assert _client().post(URL, {"text": "famma fuite fi SBZ-PLOT-01"}).status_code == 401


def test_rejects_empty_text(plot):
    assert _client(plot.owner).post(URL, {"text": ""}).status_code == 400


def test_owner_triggers_agent_and_gets_receipt(plot):
    r = _client(plot.owner).post(URL, {"text": "famma fuite fi SBZ-PLOT-01"}, format="json")
    assert r.status_code == 201
    assert "darja_parser" in r.data["skills_executed"]
    assert r.data["zk_receipt"]["zk_commitment_hash"].startswith("0x")
    assert AgentLoopExecution.objects.count() == 1


def test_other_farmer_is_forbidden(plot):
    intruder = StakeholderUser.objects.create_user("autre", password="x", role=Role.COOP_MEMBER)
    r = _client(intruder).post(URL, {"text": "famma fuite fi SBZ-PLOT-01"})
    assert r.status_code == 403
