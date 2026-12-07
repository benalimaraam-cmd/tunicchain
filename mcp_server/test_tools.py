"""Tests de la logique MCP (purs, sans serveur ni dépendance `mcp`).

Lancement : pytest mcp_server/test_tools.py -v
"""
from mcp_server.tools import (
    compute_evapotranspiration_allocation,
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
