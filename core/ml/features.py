"""Transformation des mesures « longues » (une ligne par métrique) en tableau « large »
(une colonne par métrique, une ligne par horodatage) — format attendu par IsolationForest.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import pandas as pd

# Les 3 métriques continues utilisées comme features du modèle.
RAW_FEATURES = ["MOISTURE", "FLOW", "TEMP"]


def build_feature_frame(df_long: pd.DataFrame) -> pd.DataFrame:
    """df_long [timestamp, metric_type, value]  ->  df large indexé par timestamp (MOISTURE/FLOW/TEMP)."""
    wide = (
        df_long.pivot_table(index="timestamp", columns="metric_type", values="value", aggfunc="mean")
        .sort_index()
    )
    for col in RAW_FEATURES:
        if col not in wide.columns:
            wide[col] = pd.NA
    return wide[RAW_FEATURES].ffill().bfill()
