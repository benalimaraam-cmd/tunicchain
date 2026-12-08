"""Tests unitaires des 3 Agent Skills.

Lancement : pytest skills/test_skills.py -v
- Le parser darja est pur -> testé directement.
- La skill télémétrie est testée en remplaçant `analyze_node` (pas de base).
- La skill ZK est testée sur l'engagement + le reçu de repli.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from skills.darja_parser import DarjaDialectParserSkill
from skills.zk_settlement import ZKContractSettlementSkill, compute_zk_commitment


# --------------------------- Darja parser ---------------------------------
def test_darja_detects_anomaly_intent_and_node():
    out = DarjaDialectParserSkill().run({"text": "famma fuite fi SBZ-PLOT-01 aychna?"})
    assert out["intent"] == "check_anomaly"
    assert out["node_code"] == "SBZ-PLOT-01"


def test_darja_detects_water_request_in_arabic():
    out = DarjaDialectParserSkill().run({"text": "نحتاج ماء وحصة سقي"})
    assert out["intent"] == "request_water"
    assert out["node_code"] is None


def test_darja_defaults_to_status():
    out = DarjaDialectParserSkill().run({"text": "bonjour"})
    assert out["intent"] == "status"


# --------------------------- Telemetry anomaly ----------------------------
def test_telemetry_skill_passes_through(monkeypatch):
    import skills.telemetry_anomaly as mod

    fake = {
        "is_anomaly": True,
        "severity": "CRITICAL",
        "isolation_forest_score": 0.9,
        "forecasted_deficit_24h": 12.0,
        "n_readings": 144,
    }
    monkeypatch.setattr(mod, "analyze_node", lambda node, persist=False: dict(fake))

    out = mod.TelemetryAnomalySkill().run({"node_code": "SBZ-PLOT-01"})
    assert out["node_code"] == "SBZ-PLOT-01"
    assert out["is_anomaly"] is True
    assert out["severity"] == "CRITICAL"


def test_telemetry_skill_requires_node_code():
    import skills.telemetry_anomaly as mod

    out = mod.TelemetryAnomalySkill().run({})
    assert "error" in out
    assert out["is_anomaly"] is False


# --------------------------- ZK settlement --------------------------------
def test_zk_commitment_is_deterministic():
    a = compute_zk_commitment("SBZ-PLOT-01", 42.0, 8.0)
    b = compute_zk_commitment("SBZ-PLOT-01", 42.0, 8.0)
    c = compute_zk_commitment("SBZ-PLOT-01", 42.1, 8.0)
    assert a == b
    assert a != c
    assert a.startswith("0x") and len(a) == 66  # 0x + 64 hex


def test_zk_skill_returns_commitment_and_receipt_when_lot_d_absent():
    out = ZKContractSettlementSkill().run(
        {
            "node_id": "SBZ-PLOT-01",
            "reading": 42.0,
            "quota": 8.0,
            "allocated": 5.0,
            "governorate": "Sidi Bouzid",
            "thread_id": "run-123",
        }
    )
    assert out["zk_commitment_hash"].startswith("0x")
    # Lot D non branché dans l'environnement de test -> reçu « non ancré ».
    assert out["network_name"] == "non ancré (Lot D requis)"
