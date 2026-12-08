"""Tests de l'agent LangGraph (Lot C).

- Logique d'auto-correction : testée en pur (sans LangGraph ni base).
- Bout-en-bout : exécute le vrai graphe + persiste (nécessite langgraph + django_db).

Lancement : pytest agent/test_agent.py -v

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest

from agent.nodes import (
    compute_confidence,
    correct_node,
    route_after_decision,
)


# --------------------------- Logique pure ---------------------------------
def test_route_sends_critical_anomaly_to_correction():
    state = {
        "ml_result": {"is_anomaly": True, "severity": "CRITICAL"},
        "allocation": {"recommended_allocation_units": 5.0},
        "corrections": 0,
    }
    assert route_after_decision(state) == "correct"


def test_route_settles_when_no_anomaly():
    state = {
        "ml_result": {"is_anomaly": False, "severity": "LOW"},
        "allocation": {"recommended_allocation_units": 5.0},
        "corrections": 0,
    }
    assert route_after_decision(state) == "settle"


def test_route_settles_after_max_corrections():
    state = {
        "ml_result": {"is_anomaly": True, "severity": "CRITICAL"},
        "allocation": {"recommended_allocation_units": 5.0},
        "corrections": 2,
    }
    assert route_after_decision(state) == "settle"


def test_correct_node_suspends_allocation():
    out = correct_node({"allocation": {"recommended_allocation_units": 5.0}, "corrections": 0})
    assert out["allocation"]["recommended_allocation_units"] == 0.0
    assert out["allocation"]["suspended_for_anomaly"] is True
    assert out["corrections"] == 1


def test_confidence_in_range():
    c = compute_confidence({"ml_result": {"n_readings": 120}, "parsed_intent": {"confidence": 1.0}})
    assert 0.0 <= c <= 1.0


# --------------------------- Bout-en-bout ---------------------------------
pytest.importorskip("langgraph")


@pytest.mark.django_db
def test_run_agent_normal_path_persists_execution_and_receipt():
    from agent.run import run_agent
    from core.models import OnChainZKReceipt

    execution = run_agent("Scheduled_Audit", "SBZ-PLOT-01")

    assert execution.pk is not None
    assert "telemetry_anomaly" in execution.skills_executed
    assert "zk_settlement" in execution.skills_executed
    assert "resource:quota-policy" in execution.mcp_tools_invoked
    assert "tool:compute_evapotranspiration_allocation" in execution.mcp_tools_invoked
    # Reçu ZK simulé créé (Lot D non configuré dans les tests).
    receipt = OnChainZKReceipt.objects.get(agent_execution=execution)
    assert receipt.zk_commitment_hash.startswith("0x")
    assert receipt.is_verified_on_chain is False  # simulé


@pytest.mark.django_db
def test_run_agent_critical_anomaly_suspends_irrigation(monkeypatch):
    import agent.nodes as nodes
    import skills.telemetry_anomaly as tel

    # ML -> anomalie critique ; climat sec -> l'allocation initiale serait > 0.
    monkeypatch.setattr(
        tel,
        "analyze_node",
        lambda node, persist=False: {
            "is_anomaly": True,
            "severity": "CRITICAL",
            "isolation_forest_score": 0.95,
            "forecasted_deficit_24h": 20.0,
            "n_readings": 144,
        },
    )
    monkeypatch.setattr(nodes, "_latest_climate", lambda nc: {"moisture": 10.0, "temp": 44.0, "humidity": 10.0})

    from agent.run import run_agent

    execution = run_agent("gRPC_Anomaly", "SBZ-PLOT-01")
    assert "suspendue" in execution.final_recommendation.lower()
