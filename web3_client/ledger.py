"""Engagement ZK + ancrage on-chain du règlement d'allocation d'eau.

`web3` et `solcx` sont importés PARESSEUSEMENT (dans les fonctions) : on peut donc
importer ce module, calculer un engagement et simuler un reçu SANS avoir installé
la stack blockchain — pratique pour les tests et pour les autres lots.

Config via variables d'environnement (voir .env.example) :
    BLOCKCHAIN_RPC_URL        ex. http://127.0.0.1:8545  (Anvil / Ganache / testnet)
    BLOCKCHAIN_PRIVATE_KEY    clé privée du compte qui ancre
    LEDGER_CONTRACT_ADDRESS   adresse du contrat déployé

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import hashlib
import os

_DEFAULT_SALT = "tunisovereign"
# Les montants d'eau sont des m³ (float) ; on-chain ce sont des entiers.
# On passe en milli-unités pour garder 3 décimales de précision.
_UNIT_SCALE = 1000


# ---------------------------------------------------------------------------
# 1) Engagement Zero-Knowledge  (IDENTIQUE à skills/zk_settlement.py)
# ---------------------------------------------------------------------------
def compute_zk_commitment(node_id, reading, quota, salt: str = _DEFAULT_SALT) -> str:
    """Engagement = SHA-256 d'un message canonique `{node|reading|quota|sel}`.

    On publie ce hash (pas les données brutes du capteur) : il prouve qu'une
    décision a été prise sur ces valeurs précises, sans les révéler.
    """
    msg = f"{node_id}|{reading}|{quota}|{salt}".encode("utf-8")
    return "0x" + hashlib.sha256(msg).hexdigest()


def _to_units(x: float) -> int:
    return int(round(float(x) * _UNIT_SCALE))


# ---------------------------------------------------------------------------
# 2) Ancrage simulé (hors-chaîne) — pour démo sans nœud
# ---------------------------------------------------------------------------
def simulate_settlement(
    commitment_hash: str,
    governorate: str,
    thread_id: str,
    allocated_units: float,
    max_quota_units: float,
) -> dict:
    """Reçu déterministe simulé. Applique la même règle de quota que le contrat."""
    if _to_units(allocated_units) > _to_units(max_quota_units):
        raise ValueError(
            f"Quota dépassé : {allocated_units} > {max_quota_units} (allocation refusée)"
        )
    pseudo_tx = "0x" + hashlib.sha256(
        f"tx|{commitment_hash}|{thread_id}".encode("utf-8")
    ).hexdigest()
    return {
        "tx_hash": pseudo_tx,
        "block_number": 0,
        "network_name": "simulation (hors-chaîne)",
        "simulated": True,
    }


# ---------------------------------------------------------------------------
# 3) Ancrage on-chain réel  (contrat d'interface attendu par le Lot B/C)
# ---------------------------------------------------------------------------
_ABI = [
    {
        "type": "function",
        "name": "anchorSettlement",
        "stateMutability": "nonpayable",
        "inputs": [
            {"name": "commitment", "type": "bytes32"},
            {"name": "governorate", "type": "string"},
            {"name": "threadId", "type": "string"},
            {"name": "allocatedUnits", "type": "uint256"},
            {"name": "maxQuotaUnits", "type": "uint256"},
        ],
        "outputs": [{"name": "id", "type": "uint256"}],
    },
    {
        "type": "function",
        "name": "verifyCommitment",
        "stateMutability": "view",
        "inputs": [{"name": "commitment", "type": "bytes32"}],
        "outputs": [{"name": "", "type": "bool"}],
    },
    {
        "type": "function",
        "name": "settlementCount",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
]


def _env_config() -> tuple[str, str, str]:
    rpc = os.getenv("BLOCKCHAIN_RPC_URL")
    pk = os.getenv("BLOCKCHAIN_PRIVATE_KEY")
    addr = os.getenv("LEDGER_CONTRACT_ADDRESS")
    if not (rpc and pk and addr):
        raise RuntimeError(
            "Lot D non configuré (BLOCKCHAIN_RPC_URL / BLOCKCHAIN_PRIVATE_KEY / "
            "LEDGER_CONTRACT_ADDRESS manquants). Utilise simulate_settlement() pour une démo."
        )
    return rpc, pk, addr


def anchor_settlement(
    commitment_hash: str,
    governorate: str,
    thread_id: str,
    allocated_units: float,
    max_quota_units: float,
) -> dict:
    """Ancre le règlement sur le smart contract déployé.

    Renvoie {tx_hash, block_number, network_name}. Lève RuntimeError si la stack
    blockchain n'est pas configurée (le Lot B retombe alors sur un reçu « non ancré »).
    """
    rpc, pk, addr = _env_config()
    from web3 import Web3  # import paresseux

    w3 = Web3(Web3.HTTPProvider(rpc))
    if not w3.is_connected():
        raise RuntimeError(f"Impossible de se connecter au noeud : {rpc}")

    acct = w3.eth.account.from_key(pk)
    contract = w3.eth.contract(address=Web3.to_checksum_address(addr), abi=_ABI)

    commitment_bytes = bytes.fromhex(commitment_hash[2:] if commitment_hash.startswith("0x") else commitment_hash)

    tx = contract.functions.anchorSettlement(
        commitment_bytes,
        governorate,
        thread_id,
        _to_units(allocated_units),
        _to_units(max_quota_units),
    ).build_transaction(
        {
            "from": acct.address,
            "nonce": w3.eth.get_transaction_count(acct.address),
            "gas": 300000,
            "gasPrice": w3.eth.gas_price,
        }
    )
    signed = acct.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    chain_id = w3.eth.chain_id
    return {
        # Web3.to_hex garantit le préfixe "0x" (HexBytes.hex() ne le met plus depuis web3 v7)
        "tx_hash": Web3.to_hex(receipt.transactionHash),
        "block_number": receipt.blockNumber,
        "network_name": _NETWORK_NAMES.get(chain_id, f"chain-{chain_id}"),
        "simulated": False,
    }


_NETWORK_NAMES = {
    31337: "Foundry-Anvil-Local",
    80002: "Polygon-Amoy",
    421614: "Arbitrum-Sepolia",
}
