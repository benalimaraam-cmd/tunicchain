"""Agent Skills de TuniSovereign-AI.

Trois compétences réutilisables, exposées à l'agent LangGraph (Lot C) :
- DarjaDialectParserSkill  : comprend une demande en dialecte tunisien / texte libre ;
- TelemetryAnomalySkill    : analyse l'état d'une parcelle (pont vers le ML, Lot A) ;
- ZKContractSettlementSkill : calcule l'engagement ZK et ancre le règlement (pont vers Lot D).

Chaque skill hérite de BaseAgentSkill et expose `run(payload: dict) -> dict`
(voir le contrat dans 00-ARCHITECTURE-INTERFACES.md).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from .base import BaseAgentSkill
from .darja_parser import DarjaDialectParserSkill
from .telemetry_anomaly import TelemetryAnomalySkill
from .zk_settlement import ZKContractSettlementSkill

__all__ = [
    "BaseAgentSkill",
    "DarjaDialectParserSkill",
    "TelemetryAnomalySkill",
    "ZKContractSettlementSkill",
]
