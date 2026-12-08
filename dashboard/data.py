"""Couche d'accès aux données du dashboard (Lot E).

Sépare l'ACCÈS (API REST + JWT) des TRANSFORMATIONS (pures, testables). L'app Streamlit
n'appelle que ces fonctions.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import os
from typing import Optional

import pandas as pd
import requests

DEFAULT_API_URL = os.getenv("DASHBOARD_API_URL", "http://localhost:8000/api")

# Centroïdes approximatifs des gouvernorats (pour la carte Leaflet).
GOVERNORATE_COORDS: dict[str, tuple[float, float]] = {
    "Sidi Bouzid": (35.038, 9.484),
    "Kairouan": (35.678, 10.096),
    "Gafsa": (34.425, 8.784),
    "Kasserine": (35.167, 8.836),
    "Tunis": (36.806, 10.181),
}

SEVERITY_COLOR = {"LOW": "green", "MEDIUM": "orange", "CRITICAL": "red"}


# ---------------------------------------------------------------------------
# Accès API
# ---------------------------------------------------------------------------
class TuniSovereignAPI:
    """Petit client REST avec authentification JWT."""

    def __init__(self, base_url: str = DEFAULT_API_URL, session: Optional[requests.Session] = None):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.token: Optional[str] = None

    def login(self, username: str, password: str) -> str:
        r = self.session.post(
            f"{self.base_url}/auth/login/",
            json={"username": username, "password": password},
            timeout=10,
        )
        r.raise_for_status()
        self.token = r.json()["access"]
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        return self.token

    def _get(self, path: str, params: Optional[dict] = None) -> list | dict:
        r = self.session.get(f"{self.base_url}/{path.lstrip('/')}", params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        # DRF pagination éventuelle -> on renvoie les 'results'.
        if isinstance(data, dict) and "results" in data:
            return data["results"]
        return data

    def plots(self) -> list:
        return self._get("v1/plots/")

    def telemetry(self, node_code: Optional[str] = None) -> list:
        params = {"node": node_code} if node_code else None
        return self._get("v1/telemetry/", params=params)

    def anomalies(self) -> list:
        return self._get("v1/anomalies/")

    def zk_receipts(self) -> list:
        return self._get("v1/zk-receipts/")


# ---------------------------------------------------------------------------
# Transformations pures (testables sans réseau)
# ---------------------------------------------------------------------------
def readings_to_dataframe(readings: list) -> pd.DataFrame:
    """Transforme des mesures brutes (long) en DataFrame horodaté trié."""
    if not readings:
        return pd.DataFrame(columns=["timestamp", "metric_type", "value"])
    df = pd.DataFrame(readings)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.sort_values("timestamp")
    return df


def severity_color(severity: str) -> str:
    return SEVERITY_COLOR.get(str(severity).upper(), "gray")


def governorate_coords(governorate: str, jitter: float = 0.0) -> tuple[float, float]:
    lat, lon = GOVERNORATE_COORDS.get(governorate, (34.0, 9.0))
    return lat + jitter, lon + jitter


def summarize_kpis(plots: list, anomalies: list, receipts: list) -> dict:
    """Agrège les indicateurs clés affichés en haut du dashboard."""
    by_sev = {"LOW": 0, "MEDIUM": 0, "CRITICAL": 0}
    for a in anomalies:
        sev = str(a.get("severity", "")).upper()
        if sev in by_sev:
            by_sev[sev] += 1
    return {
        "total_plots": len(plots),
        "total_anomalies": len(anomalies),
        "critical_anomalies": by_sev["CRITICAL"],
        "medium_anomalies": by_sev["MEDIUM"],
        "low_anomalies": by_sev["LOW"],
        "on_chain_receipts": len(receipts),
        "anomalies_by_severity": by_sev,
    }
