"""Tests du dashboard (Lot E) — couche données & transformations, sans réseau ni Streamlit.

Lancement : pytest dashboard/test_dashboard.py -v

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import json
from pathlib import Path

from dashboard.data import (
    TuniSovereignAPI,
    governorate_coords,
    readings_to_dataframe,
    severity_color,
    summarize_kpis,
)


def test_severity_color_mapping():
    assert severity_color("CRITICAL") == "red"
    assert severity_color("medium") == "orange"
    assert severity_color("LOW") == "green"
    assert severity_color("???") == "gray"


def test_governorate_coords_known_and_default():
    lat, lon = governorate_coords("Sidi Bouzid")
    assert 34 < lat < 36 and 9 < lon < 10
    # inconnu -> défaut (centre Tunisie)
    assert governorate_coords("Nowhere") == (34.0, 9.0)


def test_summarize_kpis_counts_by_severity():
    plots = [{"node_code": "A"}, {"node_code": "B"}]
    anomalies = [
        {"severity": "CRITICAL"},
        {"severity": "critical"},
        {"severity": "LOW"},
    ]
    receipts = [{"tx_hash": "0x1"}]
    k = summarize_kpis(plots, anomalies, receipts)
    assert k["total_plots"] == 2
    assert k["critical_anomalies"] == 2
    assert k["low_anomalies"] == 1
    assert k["on_chain_receipts"] == 1


def test_readings_to_dataframe_sorts_and_parses():
    rows = [
        {"timestamp": "2026-11-17T10:00:00Z", "metric_type": "TEMP", "value": 30},
        {"timestamp": "2026-11-17T09:00:00Z", "metric_type": "TEMP", "value": 28},
    ]
    df = readings_to_dataframe(rows)
    assert list(df["value"]) == [28, 30]  # trié par timestamp croissant


def test_readings_to_dataframe_empty():
    df = readings_to_dataframe([])
    assert df.empty


def test_api_builds_urls_and_unwraps_pagination(monkeypatch):
    calls = {}

    class FakeResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self._data

    class FakeSession:
        headers = {}

        def get(self, url, params=None, timeout=None):
            calls["url"] = url
            calls["params"] = params
            # simule une réponse paginée DRF
            return FakeResp({"results": [{"node_code": "SBZ-PLOT-01"}], "count": 1})

    api = TuniSovereignAPI(base_url="http://x/api", session=FakeSession())
    out = api.telemetry("SBZ-PLOT-01")
    assert calls["url"] == "http://x/api/v1/telemetry/"
    assert calls["params"] == {"node": "SBZ-PLOT-01"}
    assert out == [{"node_code": "SBZ-PLOT-01"}]  # 'results' déballé


def test_n8n_workflow_is_valid_json_with_expected_nodes():
    path = Path(__file__).resolve().parent / "n8n_workflow.json"
    wf = json.loads(path.read_text(encoding="utf-8"))
    names = {n["name"] for n in wf["nodes"]}
    assert "Audit planifié (1h)" in names
    assert "Lire anomalies (REST)" in names
    assert "Si CRITIQUE" in names
    assert "Alerte webhook" in names
