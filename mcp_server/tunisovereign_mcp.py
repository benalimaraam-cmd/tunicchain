"""Serveur MCP TuniSovereign — enregistrement FastMCP.

Lancement :  python mcp_server/tunisovereign_mcp.py
(ou configuré comme serveur MCP stdio dans un client compatible.)

La logique de calcul est dans `tools.py` (testée séparément, sans `mcp`).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mcp_server.tools import (
    assess_irrigation_risk as _assess_risk,
    build_darja_alert_prompt as _darja_prompt,
    compute_evapotranspiration_allocation as _compute_allocation,
    get_critical_thresholds as _get_thresholds,
    get_governorate_quota_policy as _get_policy,
)

mcp = FastMCP("TuniSovereign")


# ----------------------------- Resources (2) -----------------------------
@mcp.resource("tunisovereign://governorate/{governorate}/quota-policy")
def quota_policy(governorate: str) -> dict:
    """Politique de quota d'eau (lecture seule) pour un gouvernorat donné."""
    return _get_policy(governorate)


@mcp.resource("tunisovereign://thresholds/critical")
def critical_thresholds() -> dict:
    """Seuils normal / critique du Track 1 (humidité, sirocco, chute en 2 h)."""
    return _get_thresholds()


# ------------------------------- Tools (2) -------------------------------
@mcp.tool()
def assess_irrigation_risk(
    soil_moisture_pct: float,
    moisture_drop_2h_pct: float,
    temp_c: float,
) -> dict:
    """Classe le risque d'une parcelle (LOW / MEDIUM / CRITICAL) : fuite, vol, stress."""
    return _assess_risk(soil_moisture_pct, moisture_drop_2h_pct, temp_c)


# ------------------------------ Prompt (1) -------------------------------
@mcp.prompt()
def darja_farmer_alert(node_code: str, risk_level: str, recommendation: str) -> str:
    """Prompt pour que le LLM rédige l'alerte SMS en darja destinée à l'agriculteur."""
    return _darja_prompt(node_code, risk_level, recommendation)


@mcp.tool()
def compute_evapotranspiration_allocation(
    soil_moisture_pct: float,
    temp_c: float,
    humidity_pct: float,
    max_quota: float,
) -> dict:
    """Recommande une allocation d'eau (unités) selon l'évapotranspiration et le
    déficit d'humidité du sol, plafonnée par le quota du gouvernorat."""
    return _compute_allocation(soil_moisture_pct, temp_c, humidity_pct, max_quota)


if __name__ == "__main__":
    mcp.run()
