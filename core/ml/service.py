"""Pont entre le ML et Django : lit les mesures d'une parcelle, lance le détecteur, et
(optionnellement) enregistre un AnomalyAndForecastEvent. C'est la fonction publique que les
autres lots appellent (contrat : voir 00-ARCHITECTURE-INTERFACES.md).

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pandas as pd

from core.models import ResourceNodePlot, TelemetryReading, AnomalyAndForecastEvent
from .detector import hybrid_predict
from .features import build_feature_frame
from .forecaster import forecast_deficit_24h, CRITICAL_MOISTURE

MIN_READINGS = 10  # en-dessous, pas assez d'historique pour un modèle fiable


def _severity(is_anomaly: bool, latest_moisture: float, score: float) -> str:
    if is_anomaly and latest_moisture < CRITICAL_MOISTURE:
        return AnomalyAndForecastEvent.Severity.CRITICAL
    if is_anomaly or score >= 0.75:
        return AnomalyAndForecastEvent.Severity.MEDIUM
    return AnomalyAndForecastEvent.Severity.LOW


def analyze_node(node_code: str, persist: bool = False) -> dict:
    """Analyse l'état courant d'une parcelle.

    Renvoie : {is_anomaly, severity, isolation_forest_score, forecasted_deficit_24h, n_readings}.
    Si persist=True et qu'une anomalie est détectée, crée un AnomalyAndForecastEvent.
    """
    qs = (
        TelemetryReading.objects.filter(node__node_code=node_code)
        .order_by("timestamp")
        .values("timestamp", "metric_type", "value")
    )
    df = pd.DataFrame.from_records(qs)
    n = 0 if df.empty else df["timestamp"].nunique()

    if n < MIN_READINGS:
        return {
            "is_anomaly": False,
            "severity": AnomalyAndForecastEvent.Severity.LOW,
            "isolation_forest_score": 0.0,
            "forecasted_deficit_24h": 0.0,
            "n_readings": int(n),
        }

    wide = build_feature_frame(df)
    preds, scores, _detector = hybrid_predict(wide)

    # État « courant » = dernier horodatage.
    is_anomaly = bool(preds[-1] == 1)
    score = round(float(scores[-1]), 3)
    latest_moisture = float(wide["MOISTURE"].iloc[-1])
    deficit = forecast_deficit_24h(wide["MOISTURE"])
    severity = _severity(is_anomaly, latest_moisture, score)

    result = {
        "is_anomaly": is_anomaly,
        "severity": severity,
        "isolation_forest_score": score,
        "forecasted_deficit_24h": deficit,
        "n_readings": int(n),
    }

    if persist and is_anomaly:
        node = ResourceNodePlot.objects.filter(node_code=node_code).first()
        if node is not None:
            AnomalyAndForecastEvent.objects.create(
                node=node,
                anomaly_type="Fuite / chute d'humidité détectée par IsolationForest",
                severity=severity,
                isolation_forest_score=score,
                forecasted_deficit_24h=deficit,
            )

    return result
