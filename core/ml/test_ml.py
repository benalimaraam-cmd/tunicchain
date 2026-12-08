"""Tests unitaires du module ML (sans base de données — rapides).

Lancement : depuis la racine du projet, `pytest core/ml/test_ml.py -v`

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import numpy as np
import pandas as pd

from core.ml.detector import AnomalyDetector, hybrid_predict
from core.ml.features import build_feature_frame
from core.ml.forecaster import forecast_deficit_24h, rolling_zscore


def _synthetic_long(seed: int = 0, with_anomaly: bool = True) -> pd.DataFrame:
    """Reproduit une journée du simulateur : normal + fuite injectée entre 14h et 18h."""
    rng = np.random.default_rng(seed)
    base = pd.Timestamp("2026-11-17")
    rows = []
    for step in range(144):  # une mesure toutes les 10 min
        hour = step * 10 / 60
        anom = with_anomaly and 14 <= hour < 18
        temp = 22 + 12 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 0.8)
        pumping = 6 <= hour < 8 or 18 <= hour < 20
        flow = (45 if pumping else 2) + rng.normal(0, 1.5)
        moist = 60 - 8 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 1.2)
        if anom:
            moist -= 22
            flow += 55
        ts = base + pd.Timedelta(minutes=step * 10)
        rows += [
            (ts, "TEMP", round(temp, 2), 0),
            (ts, "FLOW", round(max(flow, 0), 2), int(anom)),
            (ts, "MOISTURE", round(max(min(moist, 100), 0), 2), int(anom)),
        ]
    return pd.DataFrame(rows, columns=["timestamp", "metric_type", "value", "is_anomaly"])


def test_detector_flags_injected_anomaly():
    df = _synthetic_long()
    wide = build_feature_frame(df[["timestamp", "metric_type", "value"]])
    preds, _scores, _det = hybrid_predict(wide, contamination=0.15)
    labels = (df.groupby("timestamp")["is_anomaly"].max()
              .reindex(wide.index).fillna(0).astype(int).to_numpy())
    true_positives = int(((preds == 1) & (labels == 1)).sum())
    # au moins 60 % de la fenêtre d'anomalie est retrouvée
    assert true_positives >= labels.sum() * 0.6


def test_evaluate_metrics(tmp_path):
    from core.ml.evaluate import evaluate_from_labels
    csv = tmp_path / "labels.csv"
    _synthetic_long().to_csv(csv, index=False)
    m = evaluate_from_labels(str(csv), contamination=0.15)
    assert 0.0 <= m["precision"] <= 1.0
    assert 0.0 <= m["recall"] <= 1.0
    assert m["f1"] >= 0.5          # le détecteur doit être nettement utile
    assert m["n_anomalies"] > 0


def test_forecaster_returns_positive_float_on_declining_moisture():
    declining = pd.Series(np.linspace(60, 30, 20))
    deficit = forecast_deficit_24h(declining)
    assert isinstance(deficit, float)
    assert deficit >= 0.0


def test_rolling_zscore_flags_spike():
    series = pd.Series([50.0] * 10 + [5.0])
    z = rolling_zscore(series)
    assert abs(z.iloc[-1]) > 1.0
