"""Agent LangGraph de TuniSovereign-AI (Lot C).

Orchestre le pipeline souverain :
  Intake (darja) -> MCP (politique de quota) -> ML (anomalie) -> Décision d'allocation
  -> (boucle d'auto-correction) -> Engagement ZK + ancrage contrat -> Persistance.

Point d'entrée : `from agent.run import run_agent`.
"""
from .run import run_agent

__all__ = ["run_agent"]
