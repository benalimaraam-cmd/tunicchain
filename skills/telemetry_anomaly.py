"""TelemetryAnomalySkill — pont vers le module ML (Lot A).

Donne à l'agent l'état courant d'une parcelle : anomalie ? gravité ? déficit prévu ?
Toute l'intelligence ML est dans `core.ml.service.analyze_node` ; cette skill ne fait
qu'adapter l'entrée/sortie au format des skills.

Contrat : run({"node_code": "SBZ-PLOT-01", "persist": False}) -> dict

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

from core.ml.service import analyze_node

from .base import BaseAgentSkill


class TelemetryAnomalySkill(BaseAgentSkill):
    name = "telemetry_anomaly"
    description = (
        "Analyse les mesures d'une parcelle via le détecteur ML (IsolationForest + "
        "z-score) : anomalie, gravité, score, déficit d'humidité prévu à 24 h."
    )

    def run(self, payload: dict) -> dict:
        node_code = payload.get("node_code")
        if not node_code:
            return {"error": "node_code manquant", "is_anomaly": False}

        persist = bool(payload.get("persist", False))
        result = analyze_node(node_code, persist=persist)
        return {"node_code": node_code, **result}
