"""État partagé circulant dans le graphe de l'agent.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

from typing import Optional, TypedDict


class AgentState(TypedDict, total=False):
    # Entrée
    thread_id: str
    trigger_source: str
    node_code: str
    darja_text: Optional[str]

    # Intake
    parsed_intent: dict

    # Contexte MCP
    governorate: str
    max_quota_units: float
    mcp_policy: dict

    # ML
    ml_result: dict
    climate: dict

    # Décision / auto-correction
    allocation: dict
    corrections: int
    correction_notes: list

    # Règlement ZK
    zk_result: dict

    # Sortie
    final_recommendation: str
    confidence: float

    # Traçabilité
    mcp_tools_invoked: list
    skills_executed: list
    errors: list
