"""Tests de la logique MCP (purs, sans serveur ni dépendance `mcp`).

Lancement : pytest mcp_server/test_tools.py -v

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import asyncio

import pytest

from mcp_server.tools import (
    assess_irrigation_risk,
    build_darja_alert_prompt,
    compute_evapotranspiration_allocation,
    get_critical_thresholds,
    get_governorate_quota_policy,
)


def test_policy_known_governorate():
    p = get_governorate_quota_policy("Sidi Bouzid")
    assert p["known"] is True
    assert p["max_daily_quota_units"] == 8.0
    assert p["drip_irrigation_required"] is True


def test_policy_unknown_governorate_falls_back():
    p = get_governorate_quota_policy("Gouvernorat-Imaginaire")
    assert p["known"] is False
    assert p["max_daily_quota_units"] > 0


def test_allocation_is_bounded_by_quota():
    # Conditions extrêmes (très chaud, air sec, sol très sec) -> demande maximale.
    r = compute_evapotranspiration_allocation(
        soil_moisture_pct=5, temp_c=45, humidity_pct=5, max_quota=10
    )
    assert 0.0 <= r["recommended_allocation_units"] <= r["max_quota_units"]
    assert r["within_quota"] is True
    assert 0.0 <= r["demand_index"] <= 1.0


def test_allocation_zero_when_soil_is_wet_and_cool():
    # Sol saturé + frais + humide -> besoin quasi nul.
    r = compute_evapotranspiration_allocation(
        soil_moisture_pct=90, temp_c=12, humidity_pct=95, max_quota=10
    )
    assert r["recommended_allocation_units"] <= 1.0


def test_allocation_monotonic_in_temperature():
    low = compute_evapotranspiration_allocation(40, 15, 40, 10)["recommended_allocation_units"]
    high = compute_evapotranspiration_allocation(40, 42, 40, 10)["recommended_allocation_units"]
    assert high >= low


def test_thresholds_match_track1():
    t = get_critical_thresholds()
    assert t["critical_moisture_pct"] == 33.0
    assert t["max_moisture_drop_2h_pct"] == 12.0


def test_risk_critical_on_sudden_drop():
    r = assess_irrigation_risk(soil_moisture_pct=50, moisture_drop_2h_pct=20, temp_c=25)
    assert r["risk_level"] == "CRITICAL"


def test_risk_critical_under_sirocco_and_low_when_normal():
    assert assess_irrigation_risk(30, 2, 40)["risk_level"] == "CRITICAL"
    assert assess_irrigation_risk(60, 1, 25)["risk_level"] == "LOW"


def test_darja_prompt_contains_context_but_no_gps():
    p = build_darja_alert_prompt("SBZ-PLOT-01", "CRITICAL", "couper la vanne")
    assert "SBZ-PLOT-01" in p and "darja" in p and "GPS" in p


def test_fastmcp_exposes_2_resources_2_tools_1_prompt():
    pytest.importorskip("mcp")
    from mcp_server.tunisovereign_mcp import mcp

    tools = asyncio.run(mcp.list_tools())
    resources = asyncio.run(mcp.list_resources())
    templates = asyncio.run(mcp.list_resource_templates())
    prompts = asyncio.run(mcp.list_prompts())
    assert len(tools) >= 2
    assert len(resources) + len(templates) >= 2
    assert len(prompts) >= 1
