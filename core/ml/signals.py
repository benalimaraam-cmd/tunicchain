"""Intégration Django du ML : signal `telemetry_ingested` (Lot A).

Le serveur gRPC envoie ce signal juste après avoir enregistré un lot de mesures.
Le récepteur lance automatiquement IsolationForest + z-score sur la fenêtre reçue et,
si une anomalie CRITIQUE est confirmée, enregistre un `AnomalyAndForecastEvent`.

Pourquoi un signal personnalisé ? `bulk_create` (utilisé par le gRPC pour la vitesse)
ne déclenche PAS `post_save` : on émet donc un signal explicite, une fois par lot.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import pandas as pd
from django.dispatch import Signal, receiver

from core.models import AnomalyAndForecastEvent, ResourceNodePlot, TelemetryReading
from .detector import hybrid_predict
from .features import build_feature_frame
from .forecaster import CRITICAL_MOISTURE, forecast_deficit_24h
from .service import MIN_READINGS

# kwargs envoyés : windows = {node_code: (timestamp_min, timestamp_max)}
telemetry_ingested = Signal()


def analyze_ingested_window(node_code: str, start, end, persist: bool = True) -> dict:
    """Analyse les mesures d'une parcelle reçues entre `start` et `end`.

    Anomalie CRITIQUE = point signalé par le ML (IsolationForest / z-score) ET humidité
    sous le seuil critique Track 1 (33 %). On combine les deux pour éviter les fausses
    alertes : IsolationForest signale toujours ~15 % des points, même un jour normal.
    """
    qs = (
        TelemetryReading.objects.filter(
            node__node_code=node_code, timestamp__gte=start, timestamp__lte=end
        )
        .order_by("timestamp")
        .values("timestamp", "metric_type", "value")
    )
    df = pd.DataFrame.from_records(qs)
    n = 0 if df.empty else df["timestamp"].nunique()
    if n < MIN_READINGS:
        return {"node_code": node_code, "critical": False, "n_readings": int(n), "n_flagged": 0}

    wide = build_feature_frame(df)
    preds, scores, _ = hybrid_predict(wide)
    flagged = preds == 1
    critical_mask = flagged & (wide["MOISTURE"].to_numpy() < CRITICAL_MOISTURE)
    critical = bool(critical_mask.any())

    result = {
        "node_code": node_code,
        "critical": critical,
        "n_readings": int(n),
        "n_flagged": int(flagged.sum()),
        "n_critical": int(critical_mask.sum()),
        "max_score": round(float(scores[critical_mask].max()), 3) if critical else 0.0,
    }

    if persist and critical:
        node = ResourceNodePlot.objects.filter(node_code=node_code).first()
        if node is not None:
            hours = wide.index[critical_mask]
            AnomalyAndForecastEvent.objects.create(
                node=node,
                anomaly_type=(
                    f"Fuite / chute d'humidité ({result['n_critical']} points, "
                    f"{hours.min():%H:%M}–{hours.max():%H:%M})"
                )[:64],
                severity=AnomalyAndForecastEvent.Severity.CRITICAL,
                isolation_forest_score=result["max_score"],
                forecasted_deficit_24h=forecast_deficit_24h(wide["MOISTURE"]),
            )
    return result


@receiver(telemetry_ingested)
def run_ml_on_ingested_batch(sender, windows: dict, **kwargs) -> list[dict]:
    """Récepteur : analyse chaque parcelle du lot reçu. Renvoie la liste des résultats."""
    return [
        analyze_ingested_window(code, start, end)
        for code, (start, end) in windows.items()
    ]


def any_critical(signal_responses) -> bool:
    """Aide pour l'émetteur : True si un récepteur a confirmé une anomalie critique."""
    return any(
        r.get("critical")
        for _receiver, results in signal_responses
        if isinstance(results, list)
        for r in results
    )


__all__ = ["telemetry_ingested", "analyze_ingested_window", "any_critical"]
