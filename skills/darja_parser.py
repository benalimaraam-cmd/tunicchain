"""DarjaDialectParserSkill — comprend une demande en dialecte tunisien (darja) ou
en texte libre (FR/AR) et en extrait une INTENTION et un CODE DE PARCELLE.

Déterministe (à base de mots-clés + regex) : pas de LLM ici. L'agent (Lot C) peut
ensuite utiliser le LLM pour les cas ambigus, mais cette skill donne un socle fiable
et explicable à l'oral.

Contrat : run({"text": "..."}) -> {"intent": str, "node_code": str | None, ...}

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import re

from .base import BaseAgentSkill

# Code parcelle, ex. "SBZ-PLOT-01", "KRN-FIELD-3"
_NODE_RE = re.compile(r"\b([A-Z]{2,4}-[A-Z]{2,6}-\d{1,3})\b")

# Mots-clés par intention (darja translittérée, arabe, français).
_INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "check_anomaly": (
        "fuite", "fuit", "anomalie", "vol", "probleme", "problème", "mochkla",
        "تسريب", "مشكل", "سرقة", "عطب",
    ),
    "request_water": (
        "eau", "quota", "arrosage", "arroser", "irrigation", "sa9i", "saqi",
        "ماء", "سقي", "تسقية", "حصة", "ري",
    ),
    "status": (
        "etat", "état", "statut", "status", "7ala", "hala",
        "حالة", "وضع",
    ),
}

_DEFAULT_INTENT = "status"


class DarjaDialectParserSkill(BaseAgentSkill):
    name = "darja_parser"
    description = (
        "Analyse une demande en dialecte tunisien / FR / AR : renvoie l'intention "
        "(check_anomaly | request_water | status) et le code de parcelle détecté."
    )

    def run(self, payload: dict) -> dict:
        text = str(payload.get("text", "")).strip()
        lowered = text.lower()

        node_match = _NODE_RE.search(text.upper())
        node_code = node_match.group(1) if node_match else None

        # Score chaque intention par nombre de mots-clés trouvés.
        scores: dict[str, int] = {}
        for intent, keywords in _INTENT_KEYWORDS.items():
            hits = sum(1 for kw in keywords if kw in lowered)
            if hits:
                scores[intent] = hits

        if scores:
            intent = max(scores, key=scores.get)
            confidence = round(min(1.0, 0.5 + 0.25 * scores[intent]), 2)
        else:
            intent = _DEFAULT_INTENT
            confidence = 0.3

        return {
            "intent": intent,
            "node_code": node_code,
            "confidence": confidence,
            "raw_text": text,
        }
