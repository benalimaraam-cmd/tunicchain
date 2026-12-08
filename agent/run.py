"""Point d'entrée de l'agent (Lot C) : `run_agent(...)`.

Exécute le graphe LangGraph puis **persiste** le résultat dans Django
(`AgentLoopExecution` + `OnChainZKReceipt`), et renvoie l'exécution.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import uuid
from typing import Optional

from .graph import build_graph


def run_agent(
    trigger_source: str,
    node_code: str,
    darja_text: Optional[str] = None,
    thread_id: Optional[str] = None,
):
    """Lance un cycle complet de l'agent et renvoie l'`AgentLoopExecution` persisté.

    Args:
        trigger_source : voir AgentLoopExecution.TriggerSource (Darja_Voice / gRPC_Anomaly / Scheduled_Audit).
        node_code      : parcelle ciblée (peut être écrasé par l'intent darja).
        darja_text     : message en dialecte (optionnel).
        thread_id      : fil de conversation (généré si absent).
    """
    from core.models import AgentLoopExecution, OnChainZKReceipt

    thread_id = thread_id or uuid.uuid4().hex[:16]

    initial: dict = {
        "thread_id": thread_id,
        "trigger_source": trigger_source,
        "node_code": node_code,
        "darja_text": darja_text,
        "mcp_tools_invoked": [],
        "skills_executed": [],
        "correction_notes": [],
        "corrections": 0,
    }

    graph = build_graph()
    final = graph.invoke(initial, {"configurable": {"thread_id": thread_id}})

    execution = AgentLoopExecution.objects.create(
        thread_id=thread_id,
        trigger_source=trigger_source,
        darja_transcript=darja_text or "",
        parsed_intent_json=final.get("parsed_intent", {}),
        mcp_tools_invoked=final.get("mcp_tools_invoked", []),
        skills_executed=final.get("skills_executed", []),
        final_recommendation=final.get("final_recommendation", ""),
        confidence_score=final.get("confidence", 0.0),
    )

    zk = final.get("zk_result") or {}
    if zk.get("tx_hash") and zk.get("zk_commitment_hash"):
        alloc = final.get("allocation", {})
        OnChainZKReceipt.objects.create(
            agent_execution=execution,
            zk_commitment_hash=zk["zk_commitment_hash"],
            public_inputs_json={
                "node_code": node_code,
                "governorate": final.get("governorate"),
                "allocated_units": alloc.get("recommended_allocation_units"),
                "max_quota_units": final.get("max_quota_units"),
            },
            tx_hash=zk["tx_hash"],
            block_number=zk.get("block_number") or 0,
            network_name=(zk.get("network_name") or "")[:32],
            is_verified_on_chain=not zk.get("simulated", False),
        )

    return execution
