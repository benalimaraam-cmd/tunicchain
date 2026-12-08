"""Tests du harnais de contexte progressif (AGENTS.md + SKILL.md).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest

from skills import DarjaDialectParserSkill, TelemetryAnomalySkill, ZKContractSettlementSkill
from skills.registry import build_agent_context, list_skill_cards, load_skill_instructions


def test_each_python_skill_has_a_skill_md_card():
    cards = {c["name"]: c["description"] for c in list_skill_cards()}
    for skill in (DarjaDialectParserSkill, TelemetryAnomalySkill, ZKContractSettlementSkill):
        assert skill.name in cards and cards[skill.name]


def test_progressive_context_loads_details_only_for_used_skills():
    ctx = build_agent_context(["darja_parser"])
    assert "AGENTS.md" in ctx and "Règles non négociables" in ctx      # niveau 0
    assert "zk_settlement :" in ctx                                    # niveau 1 : toutes les cartes
    assert "Instructions de la skill darja_parser" in ctx              # niveau 2 : skill utilisée
    assert "Instructions de la skill zk_settlement" not in ctx         # pas chargée inutilement
    with pytest.raises(KeyError):
        load_skill_instructions("inconnue")
