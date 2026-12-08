---
name: zk_settlement
description: Calcule l'engagement ZK d'une décision d'allocation et l'ancre sur le smart contract TuniSovereignLedger (Foundry Anvil) via Web3.py.
authors: Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi (TunicChain-Sovereign, BI1-G4)
---
# Skill `zk_settlement` — ZKContractSettlementSkill (skills/zk_settlement.py)

## Quand l'utiliser
Nœud `settle`, une seule fois par exécution, quand la décision est définitive.

## Entrée / sortie
- Entrée : `{"node_id", "reading", "quota", "allocated", "governorate", "thread_id", "salt"}`
- Sortie : `{"zk_commitment_hash": "0x…", "tx_hash": "0x…", "block_number": int,
  "network_name": "Foundry-Anvil-Local"}`

## Règles
- Engagement : `SHA-256(node_id | reading | quota | salt)` ; le sel est le `thread_id`
  (engagement unique par exécution, anti-rejeu).
- Le contrat refuse `allocated > quota` (`QuotaExceeded`) et un engagement déjà ancré
  (`CommitmentAlreadyAnchored`).
- Nœud indisponible : renvoyer `tx_hash = null` et `network_name = "non ancré"` ; l'agent
  produit alors un reçu simulé, clairement marqué hors-chaîne.
- Ne jamais publier la mesure brute ni l'identité de l'agriculteur.
