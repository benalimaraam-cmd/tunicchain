"""Client blockchain de TuniSovereign-AI (Lot D).

- `compute_zk_commitment(...)` : engagement Zero-Knowledge (hash SHA-256).
- `anchor_settlement(...)`     : ancre le règlement sur le smart contract (on-chain).
- `simulate_settlement(...)`   : reçu simulé hors-chaîne (démo sans nœud).

Contrat d'interface : voir 00-ARCHITECTURE-INTERFACES.md.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from .ledger import (
    anchor_settlement,
    compute_zk_commitment,
    simulate_settlement,
)

__all__ = ["compute_zk_commitment", "anchor_settlement", "simulate_settlement"]
