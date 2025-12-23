from data_loader import DataBundle
import pandas as pd
import numpy as np
from scipy import stats
from typing import Tuple, Optional

def get_sku_time_series(data: DataBundle, sku: str, freq: str = "W") -> pd.DataFrame:
    """Récupère la série temporelle pour un SKU donné."""
    orders = data.orders.copy()

    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders["DeliveryQty"] = pd.to_numeric(orders["DeliveryQty"], errors="coerce").fillna(0)
    orders["LokadNetAmount"] = pd.to_numeric(orders["LokadNetAmount"], errors="coerce").fillna(0)

    if freq not in ["W", "M"]:
        raise ValueError("freq must be 'W' (week) or 'M' (month).")

    orders = orders.dropna(subset=["date"])
    orders_sku = orders[orders["SKU"] == sku].copy()

    if len(orders_sku) == 0:
        return pd.DataFrame(columns=["period", "total_units", "total_revenue"])
    
    orders_sku["period"] = orders_sku["date"].dt.to_period(freq).dt.start_time

    orders_grouped = orders_sku.groupby("period", as_index=False).agg(
        total_units=("DeliveryQty", "sum"),
        total_revenue=("LokadNetAmount", "sum"),
    )

    orders_grouped = orders_grouped.sort_values("period")
    return orders_grouped.reset_index(drop=True)


def exponential_smoothing_forecast(
    ts: pd.Series, 
    horizon: int, 
    alpha: float = 0.3,
    beta: float = 0.1
) -> Tuple[np.ndarray, float]:
    """
    Double Exponential Smoothing (Holt's method) avec tendance.
    
    Returns:
        predictions: array des prédictions
        std_error: écart-type des erreurs pour les intervalles de confiance
    """
    ts_clean = ts.dropna()
    
    if len(ts_clean) < 2:
        mean_val = ts_clean.mean() if len(ts_clean) > 0 else 0.0
        return np.array([mean_val] * horizon), 0.0
    
    values = ts_clean.values
    
    # Initialisation
    level = values[0]
    trend = values[1] - values[0] if len(values) > 1 else 0
    
    errors = []
    
    # Lissage sur l'historique
    for i in range(1, len(values)):
        last_level = level
        level = alpha * values[i] + (1 - alpha) * (level + trend)
        trend = beta * (level - last_level) + (1 - beta) * trend
        
        # Calcul de l'erreur pour estimer l'incertitude
        predicted = last_level + trend
        errors.append(values[i] - predicted)
    
    # Calcul de l'écart-type des erreurs
    std_error = np.std(errors) if len(errors) > 0 else np.std(values) * 0.1
    
    # Prédictions futures
    predictions = []
    for h in range(1, horizon + 1):
        forecast = level + h * trend
        predictions.append(max(0, forecast))  # Pas de valeurs négatives
    
    return np.array(predictions), std_error


def seasonal_decomposition_forecast(
    ts: pd.Series,
    horizon: int,
    period: int = 4
) -> Tuple[np.ndarray, float]:
    """
    Forecasting avec décomposition saisonnière basique.
    """
    ts_clean = ts.dropna()
    
    if len(ts_clean) < period * 2:
        # Pas assez de données pour la saisonnalité
        return exponential_smoothing_forecast(ts_clean, horizon)
    
    values = ts_clean.values
    n = len(values)
    
    # Calcul de la composante saisonnière (moyenne par position dans le cycle)
    seasonal_pattern = []
    for i in range(period):
        indices = range(i, n, period)
        seasonal_pattern.append(np.mean([values[j] for j in indices if j < n]))
    
    seasonal_pattern = np.array(seasonal_pattern)
    seasonal_pattern = seasonal_pattern / np.mean(seasonal_pattern)  # Normalisation
    
    # Désaisonnalisation
    deseasonalized = []
    for i, val in enumerate(values):
        deseasonalized.append(val / seasonal_pattern[i % period])
    
    deseasonalized_series = pd.Series(deseasonalized)
    
    # Forecast sur la série désaisonnalisée
    trend_forecast, std_error = exponential_smoothing_forecast(
        deseasonalized_series, 
        horizon
    )
    
    # Ré-application de la saisonnalité
    predictions = []
    for h in range(horizon):
        seasonal_factor = seasonal_pattern[h % period]
        predictions.append(max(0, trend_forecast[h] * seasonal_factor))
    
    return np.array(predictions), std_error


def probabilistic_forecast(
    data: DataBundle,
    sku: str,
    horizon: int = 4,
    freq: str = "W",
    n_samples: int = 1000,
    use_seasonal: bool = True
) -> pd.DataFrame:
    """
    Génère un forecast probabiliste avec intervalles de confiance.
    
    Args:
        data: DataBundle contenant les données
        sku: SKU à forecaster
        horizon: nombre de périodes à prévoir
        freq: fréquence ('W' ou 'M')
        n_samples: nombre d'échantillons Monte Carlo
        use_seasonal: utiliser la décomposition saisonnière si possible
        
    Returns:
        DataFrame avec période, moyenne, percentiles et échantillons
    """
    hist = get_sku_time_series(data, sku, freq=freq)

    if hist is None or len(hist) == 0:
        return pd.DataFrame(columns=["period", "kind", "mean", "p10", "p25", "p50", "p75", "p90"])

    ts = hist.set_index("period")["total_units"]
    
    # Choix de la méthode
    if use_seasonal and len(ts) >= 8:
        period = 4 if freq == "W" else 12
        predictions, std_error = seasonal_decomposition_forecast(ts, horizon, period)
    else:
        predictions, std_error = exponential_smoothing_forecast(ts, horizon)
    
    # Ajustement de l'incertitude croissante avec l'horizon
    std_errors = std_error * np.sqrt(np.arange(1, horizon + 1))
    
    # Génération des échantillons Monte Carlo
    samples = []
    for h in range(horizon):
        # Distribution normale avec moyenne = prédiction et écart-type croissant
        sample_values = np.random.normal(predictions[h], std_errors[h], n_samples)
        # Contrainte: pas de valeurs négatives
        sample_values = np.maximum(0, sample_values)
        samples.append(sample_values)
    
    samples = np.array(samples)
    
    # Calcul des statistiques
    last_period = hist["period"].max()
    
    if freq == "W": 
        future_freq = "W-MON"
    elif freq == "M": 
        future_freq = "MS"
    else: 
        raise ValueError("freq must be 'W' (week) or 'M' (month).")

    future_periods = pd.date_range(
        start=last_period, 
        periods=horizon + 1, 
        freq=future_freq
    )[1:]

    forecast_df = pd.DataFrame({
        "period": future_periods,
        "kind": "forecast",
        "mean": predictions,
        "p10": np.percentile(samples, 10, axis=1),
        "p25": np.percentile(samples, 25, axis=1),
        "p50": np.percentile(samples, 50, axis=1),
        "p75": np.percentile(samples, 75, axis=1),
        "p90": np.percentile(samples, 90, axis=1),
    })
    
    # Ajout des échantillons pour visualisation en nuage (sans fragmentation)
    k = min(100, samples.shape[1])  # max 100 samples for viz
    sample_cols = [f"sample_{i}" for i in range(k)]

    samples_df = pd.DataFrame(
        samples[:, :k],
        columns=sample_cols
    )

    # Add all sample columns in one shot (fast, no fragmentation)
    forecast_df = pd.concat([forecast_df, samples_df], axis=1)

    
    # Historique
    hist_df = hist[["period", "total_units"]].copy()
    hist_df["kind"] = "historical"
    hist_df = hist_df.rename(columns={"total_units": "mean"})
    
    # Combiner
    result = pd.concat([hist_df, forecast_df], ignore_index=True)
    result = result.sort_values("period").reset_index(drop=True)
    
    return result


def get_sku_forecast(
    data: DataBundle, 
    sku: str, 
    horizon: int = 4, 
    freq: str = "W"
) -> pd.DataFrame:
    """
    Version compatible avec l'ancienne API mais utilisant le forecast probabiliste.
    """
    return probabilistic_forecast(data, sku, horizon, freq)