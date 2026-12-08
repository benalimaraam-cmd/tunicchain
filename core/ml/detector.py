"""Détection d'anomalies — approche hybride conforme au sujet (« IsolationForest + Z-Score »).

1. IsolationForest (non supervisé, multivarié) : repère les points statistiquement isolés.
2. Règle statistique (z-score robuste sur l'humidité) : rattrape les anomalies « en bloc »
   (fuite soutenue) qu'IsolationForest détecte mal, car il isole les points rares plutôt que
   les grappes continues.

Un point est une anomalie si l'une OU l'autre méthode le signale.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from .features import RAW_FEATURES, build_feature_frame  # noqa: F401 (ré-exporté pour les autres lots)

# Seuil : humidité à plus de 2 z-scores robustes SOUS la normale = chute anormale (fuite/vol).
MOISTURE_Z_THRESHOLD = -2.0


class AnomalyDetector:
    """IsolationForest entraîné sur les mesures brutes [MOISTURE, FLOW, TEMP]."""

    def __init__(self, contamination: float = 0.15, random_state: int = 42):
        self.contamination = contamination
        self.model = IsolationForest(
            n_estimators=200, contamination=contamination, random_state=random_state
        )

    def fit(self, wide: pd.DataFrame) -> "AnomalyDetector":
        self.model.fit(wide[RAW_FEATURES].to_numpy())
        return self

    def predict(self, wide: pd.DataFrame) -> np.ndarray:
        """IsolationForest seul : 1 = anomalie, 0 = normal."""
        return (self.model.predict(wide[RAW_FEATURES].to_numpy()) == -1).astype(int)

    def anomaly_score(self, wide: pd.DataFrame) -> np.ndarray:
        """Score 0..1 (1 = très anormal)."""
        s = -self.model.score_samples(wide[RAW_FEATURES].to_numpy())
        lo, hi = s.min(), s.max()
        return (s - lo) / (hi - lo) if hi > lo else np.zeros_like(s)


def robust_z(series: pd.Series) -> pd.Series:
    """Z-score robuste (médiane + MAD) : insensible aux valeurs extrêmes, idéal pour une dérive."""
    median = series.median()
    mad = (series - median).abs().median()
    scale = mad * 1.4826 if mad > 0 else (series.std() or 1.0)
    return (series - median) / scale


def hybrid_predict(wide: pd.DataFrame, contamination: float = 0.15):
    """Combine IsolationForest et la règle z-score sur l'humidité.

    Renvoie (predictions[0/1], scores[0..1], detector).
    """
    detector = AnomalyDetector(contamination=contamination).fit(wide)
    if_pred = detector.predict(wide)
    scores = detector.anomaly_score(wide)
    moisture_drop = (robust_z(wide["MOISTURE"]).to_numpy() <= MOISTURE_Z_THRESHOLD).astype(int)
    preds = ((if_pred == 1) | (moisture_drop == 1)).astype(int)
    return preds, scores, detector
