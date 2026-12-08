"""Harnais d'évaluation du détecteur : calcule Precision, Recall et F1-Score contre la vérité
terrain (le CSV de labels produit par le simulateur, `simulated_labels.csv`).

C'est la brique exigée par le barème : prouver que le ML fonctionne avec des métriques chiffrées.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score

from .detector import hybrid_predict
from .features import build_feature_frame


def evaluate_from_labels(csv_path: str = "simulated_labels.csv",
                        contamination: float = 0.15) -> dict:
    """Entraîne le détecteur sur les mesures et compare ses prédictions aux labels connus.

    Le CSV doit contenir : timestamp, metric_type, value, is_anomaly.
    Renvoie un dictionnaire {precision, recall, f1, n_points, n_anomalies, contamination}.
    """
    df = pd.read_csv(csv_path, parse_dates=["timestamp"])

    # Vérité terrain par horodatage : anomalie si AU MOINS une métrique est marquée anormale.
    y_true = df.groupby("timestamp")["is_anomaly"].max().astype(int)

    # Features + prédictions, alignées sur les mêmes horodatages.
    wide = build_feature_frame(df[["timestamp", "metric_type", "value"]])
    y_true = y_true.reindex(wide.index).fillna(0).astype(int)
    y_pred, _scores, _det = hybrid_predict(wide, contamination=contamination)

    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 3),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 3),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 3),
        "n_points": int(len(y_true)),
        "n_anomalies": int(y_true.sum()),
        "contamination": contamination,
    }
