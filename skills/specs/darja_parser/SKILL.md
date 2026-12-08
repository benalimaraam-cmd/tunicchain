---
name: darja_parser
description: Comprend une demande d'agriculteur en darja, français ou arabe et renvoie l'intention (check_anomaly, request_water, status) et le code de parcelle.
authors: Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi (TunicChain-Sovereign, BI1-G4)
---
# Skill `darja_parser` — DarjaDialectParserSkill (skills/darja_parser.py)

## Quand l'utiliser
Toujours en premier (nœud `intake`) lorsqu'un message texte ou vocal transcrit arrive
(API `POST /api/v1/darja-intent/`, n8n, Telegram).

## Entrée / sortie
- Entrée : `{"text": "famma fuite fi SBZ-PLOT-01, el ma yhrab"}`
- Sortie : `{"intent": "check_anomaly", "node_code": "SBZ-PLOT-01", "confidence": 1.0, "raw_text": "..."}`

## Règles
- Le code de parcelle suit le motif `XXX-XXXX-NN` ; s'il manque, laisser `node_code` à `null`
  (l'API répond alors 400 et demande la parcelle).
- Intention par mots-clés pondérés (darja latin et arabe) ; sans mot-clé reconnu → `status`.
- Ne jamais inventer de parcelle ni d'intention.
