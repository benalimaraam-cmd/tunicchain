---
name: telemetry_anomaly
description: Analyse les mesures d'une parcelle avec le détecteur ML (IsolationForest + z-score) et renvoie anomalie, gravité, score et déficit d'humidité prévu à 24 h.
authors: Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi (TunicChain-Sovereign, BI1-G4)
---
# Skill `telemetry_anomaly` — TelemetryAnomalySkill (skills/telemetry_anomaly.py)

## Quand l'utiliser
Nœud `ml`, après avoir identifié la parcelle, avant toute décision d'allocation.

## Entrée / sortie
- Entrée : `{"node_code": "SBZ-PLOT-01", "persist": true}`
- Sortie : `{"is_anomaly": bool, "severity": "LOW|MEDIUM|CRITICAL", "isolation_forest_score": float,
  "forecasted_deficit_24h": float, "n_readings": int}`

## Règles
- Moins de 10 horodatages : pas de modèle fiable → `is_anomaly = false`, gravité `LOW`.
- `CRITICAL` = point signalé par le ML **et** humidité < 33 % (seuil Track 1).
- Une gravité `CRITICAL` impose la règle n° 2 d'`AGENTS.md` : pas d'irrigation.
- `node_code` absent → renvoyer `{"error": "node_code manquant"}` sans lever d'exception.
