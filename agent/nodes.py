"""Nœuds (étapes) du graphe de l'agent.

Chaque nœud prend l'état et renvoie un *patch* d'état (dict partiel). Les fonctions
sont volontairement simples et monkeypatchables (helpers DB isolés) pour être testées
sans LangGraph ni grosse base de données.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import os

from mcp_server.tools import (
    compute_evapotranspiration_allocation,
    get_governorate_quota_policy,
)
from skills.darja_parser import DarjaDialectParserSkill
from skills.telemetry_anomaly import TelemetryAnomalySkill
from skills.zk_settlement import ZKContractSettlementSkill

MAX_CORRECTIONS = 2
DEFAULT_HUMIDITY = 40.0  # l'humidité de l'air n'est pas mesurée par les capteurs sol


# --------------------------------------------------------------------------
# Helpers DB (isolés -> faciles à monkeypatcher dans les tests)
# --------------------------------------------------------------------------
def _node_context(node_code: str) -> tuple[str, float]:
    """Renvoie (gouvernorat, quota_journalier) depuis la coopérative du nœud."""
    from core.models import ResourceNodePlot

    node = (
        ResourceNodePlot.objects.select_related("coop")
        .filter(node_code=node_code)
        .first()
    )
    if node is None:
        return "Sidi Bouzid", 8.0
    return node.coop.governorate, float(node.coop.daily_quota_limit)


def _latest_climate(node_code: str) -> dict:
    """Dernières valeurs MOISTURE / TEMP du nœud (humidité air = défaut)."""
    from core.models import TelemetryReading

    latest = {}
    for metric in ("MOISTURE", "TEMP"):
        row = (
            TelemetryReading.objects.filter(node__node_code=node_code, metric_type=metric)
            .order_by("-timestamp")
            .values_list("value", flat=True)
            .first()
        )
        if row is not None:
            latest[metric] = float(row)
    return {
        "moisture": latest.get("MOISTURE", 50.0),
        "temp": latest.get("TEMP", 30.0),
        "humidity": DEFAULT_HUMIDITY,
    }


# --------------------------------------------------------------------------
# Nœuds du graphe
# --------------------------------------------------------------------------
def intake_node(state: dict) -> dict:
    """Comprend la demande (darja) ou marque l'origine du déclenchement."""
    darja = state.get("darja_text")
    skills = list(state.get("skills_executed", []))
    if darja:
        parsed = DarjaDialectParserSkill().run({"text": darja})
        skills.append("darja_parser")
        patch = {"parsed_intent": parsed, "skills_executed": skills}
        if parsed.get("node_code"):
            patch["node_code"] = parsed["node_code"]
        return patch
    return {"parsed_intent": {"intent": "scheduled_audit", "node_code": state.get("node_code")}}


def mcp_context_node(state: dict) -> dict:
    """Récupère la politique de quota (ressource MCP) + le quota réel de la coop."""
    gov, quota = _node_context(state["node_code"])
    policy = get_governorate_quota_policy(gov)
    tools = list(state.get("mcp_tools_invoked", [])) + ["resource:quota-policy"]
    return {
        "governorate": gov,
        "max_quota_units": quota,
        "mcp_policy": policy,
        "mcp_tools_invoked": tools,
    }


def ml_node(state: dict) -> dict:
    """Analyse l'état de la parcelle via le ML (Lot A)."""
    res = TelemetryAnomalySkill().run({"node_code": state["node_code"], "persist": True})
    skills = list(state.get("skills_executed", [])) + ["telemetry_anomaly"]
    return {"ml_result": res, "skills_executed": skills}


def decide_node(state: dict) -> dict:
    """Propose une allocation d'eau (outil MCP d'évapotranspiration).

    Si la décision a déjà été corrigée (suspendue pour anomalie), on NE recalcule PAS
    (on ne ré-arrose pas une parcelle en fuite) : la boucle converge alors vers `settle`.
    """
    prev = state.get("allocation", {})
    if prev.get("suspended_for_anomaly"):
        return {"allocation": prev, "climate": state.get("climate", {})}

    climate = _latest_climate(state["node_code"])
    alloc = compute_evapotranspiration_allocation(
        soil_moisture_pct=climate["moisture"],
        temp_c=climate["temp"],
        humidity_pct=climate["humidity"],
        max_quota=state.get("max_quota_units", 8.0),
    )
    tools = list(state.get("mcp_tools_invoked", [])) + ["tool:compute_evapotranspiration_allocation"]
    return {
        "climate": climate,
        "allocation": alloc,
        "mcp_tools_invoked": tools,
        "corrections": state.get("corrections", 0),
        "correction_notes": list(state.get("correction_notes", [])),
    }


def route_after_decision(state: dict) -> str:
    """Arête conditionnelle : faut-il corriger la décision, ou régler ?

    Règle de souveraineté : on **n'irrigue pas** une parcelle en anomalie CRITIQUE
    (fuite/vol probable) — il faut d'abord couper, pas arroser.
    """
    ml = state.get("ml_result", {})
    alloc = state.get("allocation", {})
    is_critical = ml.get("is_anomaly") and ml.get("severity") == "CRITICAL"
    allocating = alloc.get("recommended_allocation_units", 0) > 0
    if is_critical and allocating and state.get("corrections", 0) < MAX_CORRECTIONS:
        return "correct"
    return "settle"


def correct_node(state: dict) -> dict:
    """Auto-correction : coupe l'allocation sur anomalie critique."""
    alloc = dict(state.get("allocation", {}))
    notes = list(state.get("correction_notes", []))
    alloc["recommended_allocation_units"] = 0.0
    alloc["suspended_for_anomaly"] = True
    notes.append("Allocation suspendue : anomalie critique détectée (fermeture vanne avant arrosage).")
    return {
        "allocation": alloc,
        "correction_notes": notes,
        "corrections": state.get("corrections", 0) + 1,
    }


def settle_node(state: dict) -> dict:
    """Engagement ZK + ancrage (Lot D), puis recommandation finale + confiance."""
    alloc = state.get("allocation", {})
    climate = state.get("climate", {})
    quota = state.get("max_quota_units", 8.0)
    thread_id = state["thread_id"]

    zk = ZKContractSettlementSkill().run(
        {
            "node_id": state["node_code"],
            "reading": climate.get("moisture", 0.0),
            "quota": quota,
            "allocated": alloc.get("recommended_allocation_units", 0.0),
            "governorate": state.get("governorate", "inconnu"),
            "thread_id": thread_id,
            "salt": thread_id,  # engagement unique par run (anti-rejeu / clé DB)
        }
    )
    # Si le Lot D n'est pas branché, on produit un reçu simulé (démo hors-chaîne).
    if zk.get("tx_hash") is None:
        from web3_client.ledger import simulate_settlement

        sim = simulate_settlement(
            zk["zk_commitment_hash"],
            state.get("governorate", "inconnu"),
            thread_id,
            alloc.get("recommended_allocation_units", 0.0),
            quota,
        )
        zk = {**zk, **sim}

    skills = list(state.get("skills_executed", [])) + ["zk_settlement"]
    recommendation = build_recommendation(state, zk)
    confidence = compute_confidence(state)
    return {
        "zk_result": zk,
        "skills_executed": skills,
        "final_recommendation": recommendation,
        "confidence": confidence,
    }


# --------------------------------------------------------------------------
# Recommandation + confiance
# --------------------------------------------------------------------------
def build_recommendation(state: dict, zk: dict) -> str:
    """Texte de recommandation. Utilise Groq si une clé est fournie, sinon un gabarit."""
    ml = state.get("ml_result", {})
    alloc = state.get("allocation", {})
    allocated = alloc.get("recommended_allocation_units", 0.0)
    gov = state.get("governorate", "inconnu")
    node = state.get("node_code", "?")

    base = (
        f"Parcelle {node} ({gov}) : "
        + (
            "ANOMALIE CRITIQUE — irrigation suspendue, fermeture de vanne recommandée."
            if alloc.get("suspended_for_anomaly")
            else f"allocation recommandée {allocated} unités (quota {state.get('max_quota_units')})."
        )
        + f" Anomalie={ml.get('is_anomaly')} (gravité {ml.get('severity')})."
        + f" Engagement ancré : {zk.get('network_name')}."
    )

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return base
    try:  # pragma: no cover - dépend d'un service externe
        from groq import Groq

        from skills.registry import build_agent_context

        # Contexte progressif : AGENTS.md + cartes des skills + détail des seules skills utilisées.
        context = build_agent_context(state.get("skills_executed", []))
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            messages=[
                {"role": "system", "content": "Tu es un conseiller en irrigation souveraine. Réponds en 2 phrases, "
                                              "en français, en respectant ce contexte :\n\n" + context},
                {"role": "user", "content": base},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return base


def compute_confidence(state: dict) -> float:
    """Score de confiance simple et explicable [0,1]."""
    conf = 0.6
    ml = state.get("ml_result", {})
    if ml.get("n_readings", 0) >= 100:
        conf += 0.2
    parsed = state.get("parsed_intent", {})
    conf += 0.2 * float(parsed.get("confidence", 0.0))
    return round(min(1.0, conf), 2)
