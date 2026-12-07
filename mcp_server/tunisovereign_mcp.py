"""Serveur MCP TuniSovereign — enregistrement FastMCP.

Lancement :  python mcp_server/tunisovereign_mcp.py
(ou configuré comme serveur MCP stdio dans un client compatible.)

La logique de calcul est dans `tools.py` (testée séparément, sans `mcp`).
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mcp_server.tools import (
    compute_evapotranspiration_allocation as _compute_allocation,
    get_governorate_quota_policy as _get_policy,
)

mcp = FastMCP("TuniSovereign")


@mcp.resource("tunisovereign://governorate/{governorate}/quota-policy")
def quota_policy(governorate: str) -> dict:
    """Politique de quota d'eau (lecture seule) pour un gouvernorat donné."""
    return _get_policy(governorate)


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
