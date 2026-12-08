"""Configuration commune de pytest (Lot D).

Les tests doivent être reproductibles SANS blockchain : même si docker compose fournit
un noeud Anvil (BLOCKCHAIN_RPC_URL…), on retire ces variables pendant les tests pour
que l'ancrage retombe en mode « non ancré / simulé », comme attendu par les tests.
L'ancrage réel sur Anvil se vérifie en démo (agent + docker compose), pas en test unitaire.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pytest

_BLOCKCHAIN_VARS = ("BLOCKCHAIN_RPC_URL", "BLOCKCHAIN_PRIVATE_KEY", "LEDGER_CONTRACT_ADDRESS")


@pytest.fixture(autouse=True)
def _sans_blockchain(monkeypatch):
    for var in _BLOCKCHAIN_VARS:
        monkeypatch.delenv(var, raising=False)
