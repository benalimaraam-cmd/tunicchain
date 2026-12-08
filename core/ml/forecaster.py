"""Prévision simple par statistiques glissantes (rolling z-score) + projection du déficit à 24 h.

On ne fait pas de deep learning : une moyenne/écart-type glissants suffisent à repérer une dérive,
et une extrapolation linéaire de la pente récente donne un déficit prévisionnel exploitable.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import numpy as np
import pandas as pd

CRITICAL_MOISTURE = 33.0  # seuil critique Track 1 (guide)


def rolling_zscore(series: pd.Series, window: int = 6) -> pd.Series:
    """Écart à la normale locale, en nombre d'écarts-types. |z| élevé = valeur inhabituelle."""
    mean = series.rolling(window, min_periods=1).mean()
    std = series.rolling(window, min_periods=1).std().fillna(0).replace(0, 1.0)
    return (series - mean) / std


def forecast_deficit_24h(moisture: pd.Series, steps_per_day: int = 144,
                         critical: float = CRITICAL_MOISTURE) -> float:
    """Projette l'humidité du sol 24 h en avant à partir de la pente récente.

    Renvoie le déficit prévu (combien d'humidité manquera sous le seuil critique), 0 si tout va bien.
    steps_per_day = 144 correspond à une mesure toutes les 10 min (24*60/10).
    """
    if len(moisture) < 3:
        return 0.0
    recent = moisture.tail(min(len(moisture), 12)).to_numpy(dtype=float)
    # pente moyenne par pas de temps
    slope = np.mean(np.diff(recent)) if len(recent) > 1 else 0.0
    projected = recent[-1] + slope * steps_per_day
    deficit = max(0.0, critical - projected)
    return round(float(deficit), 2)
