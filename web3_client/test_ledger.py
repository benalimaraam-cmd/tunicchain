"""Tests du Lot D (sans noeud blockchain, sans web3 installé).

Lancement : pytest web3_client/test_ledger.py -v

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest

from web3_client.ledger import (
    anchor_settlement,
    compute_zk_commitment,
    simulate_settlement,
)


def test_commitment_is_deterministic_and_well_formed():
    a = compute_zk_commitment("SBZ-PLOT-01", 42.0, 8.0)
    b = compute_zk_commitment("SBZ-PLOT-01", 42.0, 8.0)
    assert a == b
    assert a.startswith("0x") and len(a) == 66


def test_commitment_matches_lot_b_skill():
    """L'engagement doit être IDENTIQUE à celui calculé côté skill (Lot B),
    sinon les hash ne correspondraient pas on-chain."""
    from skills.zk_settlement import compute_zk_commitment as skill_commit

    assert compute_zk_commitment("KRN-FIELD-3", 55.5, 10.0) == skill_commit(
        "KRN-FIELD-3", 55.5, 10.0
    )


def test_simulate_settlement_structure():
    r = simulate_settlement("0xabc", "Sidi Bouzid", "run-1", allocated_units=5.0, max_quota_units=8.0)
    assert r["tx_hash"].startswith("0x")
    assert r["simulated"] is True
    assert r["network_name"].startswith("simulation")


def test_simulate_settlement_rejects_over_quota():
    with pytest.raises(ValueError):
        simulate_settlement("0xabc", "Sidi Bouzid", "run-1", allocated_units=9.0, max_quota_units=8.0)


def test_anchor_requires_configuration(monkeypatch):
    for var in ("BLOCKCHAIN_RPC_URL", "BLOCKCHAIN_PRIVATE_KEY", "LEDGER_CONTRACT_ADDRESS"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(RuntimeError):
        anchor_settlement("0xabc", "Sidi Bouzid", "run-1", 5.0, 8.0)


def test_contract_source_exposes_required_interface():
    from pathlib import Path

    src = (Path(__file__).resolve().parent.parent / "contracts" / "TuniSovereignLedger.sol").read_text(
        encoding="utf-8"
    )
    assert "function anchorSettlement" in src
    assert "function verifyCommitment" in src
    assert "QuotaExceeded" in src
    assert "CommitmentAlreadyAnchored" in src
