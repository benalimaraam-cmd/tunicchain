"""Compile et déploie TuniSovereignLedger.sol (Lot D).

Usage (avec un noeud local lancé, ex. `anvil` ou Ganache) :
    export BLOCKCHAIN_RPC_URL=http://127.0.0.1:8545
    export BLOCKCHAIN_PRIVATE_KEY=0x...   # un compte financé du noeud
    python -m web3_client.deploy

Affiche l'adresse déployée -> à mettre dans LEDGER_CONTRACT_ADDRESS.
Nécessite : py-solc-x (dans le Pipfile) et web3.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import os
from pathlib import Path

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "TuniSovereignLedger.sol"
SOLC_VERSION = "0.8.20"


def compile_contract() -> tuple[dict, str]:
    """Compile le contrat et renvoie (abi, bytecode)."""
    from solcx import compile_standard, install_solc

    install_solc(SOLC_VERSION)
    source = CONTRACT_PATH.read_text(encoding="utf-8")
    compiled = compile_standard(
        {
            "language": "Solidity",
            "sources": {"TuniSovereignLedger.sol": {"content": source}},
            "settings": {
                "outputSelection": {
                    "*": {"*": ["abi", "evm.bytecode.object"]}
                }
            },
        },
        solc_version=SOLC_VERSION,
    )
    c = compiled["contracts"]["TuniSovereignLedger.sol"]["TuniSovereignLedger"]
    return c["abi"], c["evm"]["bytecode"]["object"]


def _wait_for_node(w3, timeout_s: int = 60) -> None:
    """Attend que le noeud (Anvil) réponde : utile au démarrage de docker compose."""
    import time

    for _ in range(timeout_s):
        if w3.is_connected():
            return
        time.sleep(1)
    raise RuntimeError("Noeud blockchain injoignable : " + str(w3.provider))


def deploy() -> str:
    from web3 import Web3

    rpc = os.environ["BLOCKCHAIN_RPC_URL"]
    pk = os.environ["BLOCKCHAIN_PRIVATE_KEY"]

    w3 = Web3(Web3.HTTPProvider(rpc))
    _wait_for_node(w3)

    # Idempotent : si le contrat est déjà à l'adresse attendue, on ne redéploie pas
    # (sinon un 2e `docker compose up` créerait le contrat à une AUTRE adresse).
    expected = os.getenv("LEDGER_CONTRACT_ADDRESS")
    if expected and w3.eth.get_code(Web3.to_checksum_address(expected)):
        print(f"TuniSovereignLedger deja deploye a : {expected}")
        return expected

    abi, bytecode = compile_contract()
    acct = w3.eth.account.from_key(pk)

    Ledger = w3.eth.contract(abi=abi, bytecode=bytecode)
    tx = Ledger.constructor().build_transaction(
        {
            "from": acct.address,
            "nonce": w3.eth.get_transaction_count(acct.address),
            "gas": 1_500_000,
            "gasPrice": w3.eth.gas_price,
        }
    )
    signed = acct.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    print(f"TuniSovereignLedger deploye a : {receipt.contractAddress}")
    print("-> exporte LEDGER_CONTRACT_ADDRESS avec cette valeur.")
    return receipt.contractAddress


if __name__ == "__main__":
    deploy()
