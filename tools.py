"""Logique métier pure du serveur MCP — AUCUNE dépendance à `mcp`.

On sépare volontairement le calcul (ici) de l'enregistrement FastMCP
(`tunisovereign_mcp.py`) pour pouvoir tester la logique sans lancer de serveur.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# RESSOURCE : politique de quota d'eau par gouvernorat tunisien.
# Valeurs pédagogiques (souveraineté hydrique) — unités = m³/jour par parcelle.
# ---------------------------------------------------------------------------
TARGET_MOISTURE = 60.0  # cible agronomique d'humidité du sol (%)

GOVERNORATE_QUOTA_POLICY: dict[str, dict] = {
    "sidi-bouzid": {
        "aquifer": "Nappe de Sidi Bouzid (surexploitée)",
        "stress_level": "critique",
        "max_daily_quota_units": 8.0,
        "drip_irrigation_required": True,
    },
    "kairouan": {
        "aquifer": "Nappe de Kairouan",
        "stress_level": "élevé",
        "max_daily_quota_units": 10.0,
        "drip_irrigation_required": True,
    },
    "gafsa": {
        "aquifer": "Nappe du bassin minier de Gafsa",
        "stress_level": "élevé",
        "max_daily_quota_units": 9.0,
        "drip_irrigation_required": True,
    },
    "kasserine": {
        "aquifer": "Nappe de Kasserine",
        "stress_level": "modéré",
        "max_daily_quota_units": 12.0,
        "drip_irrigation_required": False,
    },
}

_DEFAULT_POLICY = {
    "aquifer": "Nappe non référencée",
    "stress_level": "inconnu",
    "max_daily_quota_units": 10.0,
    "drip_irrigation_required": True,
}


def _normalize(governorate: str) -> str:
    return governorate.strip().lower().replace(" ", "-").replace("_", "-")


def get_governorate_quota_policy(governorate: str) -> dict:
    """Renvoie la politique de quota d'un gouvernorat (ressource MCP, lecture seule)."""
    key = _normalize(governorate)
    policy = GOVERNORATE_QUOTA_POLICY.get(key)
    if policy is None:
        return {"governorate": governorate, "known": False, **_DEFAULT_POLICY}
    return {"governorate": governorate, "known": True, **policy}


# ---------------------------------------------------------------------------
# OUTIL : allocation d'eau basée sur l'évapotranspiration.
# ---------------------------------------------------------------------------
def compute_evapotranspiration_allocation(
    soil_moisture_pct: float,
    temp_c: float,
    humidity_pct: float,
    max_quota: float,
) -> dict:
    """Calcule une allocation d'eau recommandée (unités), plafonnée par le quota.

    Modèle simplifié (inspiré FAO-56, sans rayonnement — usage pédagogique) :
    - ET0 proxy (mm/jour) croît avec la température et la sécheresse de l'air ;
    - le besoin augmente avec le déficit d'humidité du sol vs la cible agronomique ;
    - l'allocation est bornée à [0, max_quota].
    """
    soil_moisture_pct = max(0.0, min(100.0, float(soil_moisture_pct)))
    humidity_pct = max(0.0, min(100.0, float(humidity_pct)))
    temp_c = float(temp_c)
    max_quota = max(0.0, float(max_quota))

    # ET0 proxy : plus il fait chaud et sec, plus l'évapotranspiration est forte.
    et0 = max(0.0, 0.017 * max(temp_c, 0.0) * (100.0 - humidity_pct) / 10.0)

    deficit = max(0.0, TARGET_MOISTURE - soil_moisture_pct)

    # Indice de demande dans [0, 1] : combine demande évaporative et déficit du sol.
    demand_index = min(1.0, (et0 / 8.0) * (0.5 + 0.5 * deficit / TARGET_MOISTURE))

    allocated = round(max_quota * demand_index, 2)

    return {
        "et0_mm_day": round(et0, 2),
        "soil_moisture_pct": round(soil_moisture_pct, 2),
        "moisture_deficit_pct": round(deficit, 2),
        "demand_index": round(demand_index, 3),
        "recommended_allocation_units": allocated,
        "max_quota_units": round(max_quota, 2),
        "within_quota": allocated <= max_quota + 1e-9,
    }
