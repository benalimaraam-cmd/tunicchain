"""ZKContractSettlementSkill — engagement Zero-Knowledge + ancrage on-chain.

Deux étapes :
1. Calcule un ENGAGEMENT ZK (hash SHA-256 de {node, mesure, quota, sel}) : prouve la
   décision sans révéler les données brutes du capteur.
2. ANCRE le règlement sur le smart contract (Lot D) via `web3_client.ledger`.

Si le Lot D n'est pas encore branché (web3_client absent / pas de nœud), la skill
renvoie un reçu clairement marqué « non ancré » sans planter — l'agent reste utilisable.

Contrat : run({node_id, reading, quota, allocated, governorate, thread_id, salt?}) -> dict

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import hashlib

from .base import BaseAgentSkill

_DEFAULT_SALT = "tunisovereign"


def compute_zk_commitment(node_id, reading, quota, salt: str = _DEFAULT_SALT) -> str:
    """Engagement ZK = SHA-256 d'un message canonique. Identique à la fonction du
    Lot D (web3_client.ledger) pour que les hash correspondent on-chain."""
    msg = f"{node_id}|{reading}|{quota}|{salt}".encode("utf-8")
    return "0x" + hashlib.sha256(msg).hexdigest()


class ZKContractSettlementSkill(BaseAgentSkill):
    name = "zk_settlement"
    description = (
        "Calcule l'engagement ZK d'une décision d'allocation et l'ancre sur le "
        "smart contract TuniSovereignLedger (Lot D)."
    )

    def run(self, payload: dict) -> dict:
        node_id = payload["node_id"]
        reading = payload["reading"]
        quota = payload["quota"]
        salt = payload.get("salt", _DEFAULT_SALT)

        commitment = compute_zk_commitment(node_id, reading, quota, salt)
        receipt = self._anchor(commitment, payload)
        return {"zk_commitment_hash": commitment, **receipt}

    @staticmethod
    def _anchor(commitment: str, payload: dict) -> dict:
        """Ancre on-chain via le Lot D si disponible, sinon reçu « non ancré »."""
        try:
            from web3_client.ledger import anchor_settlement  # Lot D

            return anchor_settlement(
                commitment,
                payload.get("governorate", "inconnu"),
                payload.get("thread_id", ""),
                payload.get("allocated", 0),
                payload.get("quota", 0),
            )
        except Exception as exc:  # Lot D pas encore branché / nœud indisponible
            return {
                "tx_hash": None,
                "block_number": None,
                "network_name": "non ancré (Lot D requis)",
                "anchor_error": str(exc),
            }
