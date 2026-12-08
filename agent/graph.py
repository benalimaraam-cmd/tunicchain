"""Construction du graphe LangGraph (StateGraph) de l'agent.

Flux :
    intake -> mcp_context -> ml -> decide -> [correct -> decide*]  -> settle -> END
                                              (boucle d'auto-correction conditionnelle)

* La correction coupe l'allocation puis repasse par la décision/validation jusqu'à ce
  que l'état soit cohérent (ou que MAX_CORRECTIONS soit atteint).

Checkpointing : MemorySaver par défaut ; PostgresSaver si POSTGRES_HOST est défini
(permet la reprise / la persistance du fil `thread_id`).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import os

from langgraph.graph import END, StateGraph

from .nodes import (
    correct_node,
    decide_node,
    intake_node,
    mcp_context_node,
    ml_node,
    route_after_decision,
    settle_node,
)
from .state import AgentState


_POSTGRES_SAVER = None  # une seule connexion de checkpointing, réutilisée par tous les appels


def _build_checkpointer():
    """MemorySaver par défaut ; tente PostgresSaver si une base est configurée."""
    global _POSTGRES_SAVER
    if os.getenv("POSTGRES_HOST"):
        if _POSTGRES_SAVER is not None and not _POSTGRES_SAVER.conn.closed:
            return _POSTGRES_SAVER
        try:  # pragma: no cover - dépend d'une base externe
            from langgraph.checkpoint.postgres import PostgresSaver
            from psycopg import Connection
            from psycopg.rows import dict_row

            dsn = (
                f"postgresql://{os.getenv('POSTGRES_USER','tunicchain')}:"
                f"{os.getenv('POSTGRES_PASSWORD','tunicchain')}@{os.getenv('POSTGRES_HOST')}:"
                f"{os.getenv('POSTGRES_PORT','5432')}/{os.getenv('POSTGRES_DB','tunicchain')}"
            )
            # Connexion ouverte directement (et gardée en mémoire) : avec
            # `from_conn_string(...).__enter__()`, le context manager était détruit par le
            # ramasse-miettes, ce qui FERMAIT la connexion -> "the connection is closed".
            conn = Connection.connect(
                dsn, autocommit=True, prepare_threshold=0, row_factory=dict_row
            )
            saver = PostgresSaver(conn)
            saver.setup()
            _POSTGRES_SAVER = saver
            return saver
        except Exception:
            pass
    from langgraph.checkpoint.memory import MemorySaver

    return MemorySaver()


def build_graph(checkpointer=None):
    """Compile et renvoie le graphe exécutable de l'agent."""
    g = StateGraph(AgentState)

    g.add_node("intake", intake_node)
    g.add_node("mcp_context", mcp_context_node)
    g.add_node("ml", ml_node)
    g.add_node("decide", decide_node)
    g.add_node("correct", correct_node)
    g.add_node("settle", settle_node)

    g.set_entry_point("intake")
    g.add_edge("intake", "mcp_context")
    g.add_edge("mcp_context", "ml")
    g.add_edge("ml", "decide")
    g.add_conditional_edges(
        "decide", route_after_decision, {"correct": "correct", "settle": "settle"}
    )
    g.add_edge("correct", "decide")  # boucle d'auto-correction
    g.add_edge("settle", END)

    if checkpointer is None:
        checkpointer = _build_checkpointer()
    return g.compile(checkpointer=checkpointer)
