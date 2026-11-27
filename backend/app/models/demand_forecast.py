'''Demand forecasting utilities using Prophet.

This module generates a synthetic two‑year daily cargo volume series for a given
warehouse, fits a Prophet model with weekly and yearly (monthly) seasonality,
and produces a 14‑day forecast with confidence intervals.
'''

import pandas as pd
import numpy as np
from prophet import Prophet
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Synthetic data generation
# ---------------------------------------------------------------------------
def _synthetic_daily_series(warehouse_id: int, days: int = 730, seed: int = 42) -> pd.DataFrame:
    """Return a DataFrame with two years of daily cargo volumes.

    The series combines:
    * A base level (random per warehouse)
    * Weekly pattern (higher on weekdays, lower on weekends)
    * Monthly pattern (higher at month start, lower mid‑month)
    * Random noise
    """
    rng = np.random.default_rng(seed + warehouse_id)
    start_date = datetime.today() - timedelta(days=days)
    dates = pd.date_range(start=start_date, periods=days, freq='D')

    # Base level
    base = rng.uniform(80, 120)

    # Weekly effect: Mon‑Fri higher, Sat‑Sun lower
    weekly = dates.weekday < 5
    weekly_factor = np.where(weekly, 1.2, 0.8)

    # Monthly effect: peak at start of month (day 1‑5), dip mid month (day 15‑20)
    day_of_month = dates.day
    monthly_factor = np.where(day_of_month <= 5, 1.15,
                               np.where((day_of_month >= 15) & (day_of_month <= 20), 0.85, 1.0))

    noise = rng.normal(0, 5, size=days)
    volume = base * weekly_factor * monthly_factor + noise
    volume = np.clip(volume, 0, None)  # no negative volume

    df = pd.DataFrame({
        'ds': dates,
        'y': volume,
    })
    return df

# ---------------------------------------------------------------------------
# Forecast function
# ---------------------------------------------------------------------------
def forecast_14_days(warehouse_id: int) -> pd.DataFrame:
    """Fit Prophet on synthetic data and forecast the next 14 days.

    Returns a DataFrame with columns:
        ds (date), yhat (forecast), yhat_lower, yhat_upper
    """
    df = _synthetic_daily_series(warehouse_id)
    model = Prophet(yearly_seasonality=False, weekly_seasonality=True, daily_seasonality=False)
    # Add monthly seasonality manually (approx 30.5 days)
    model.add_seasonality(name='monthly', period=30.5, fourier_order=5)
    model.fit(df)

    future = model.make_future_dataframe(periods=14)
    forecast = model.predict(future)
    # Keep only the forecast horizon (last 14 rows)
    result = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(14).reset_index(drop=True)
    return result

# ---------------------------------------------------------------------------
# Helper for API – returns a plain‑dict list for JSON serialization
# ---------------------------------------------------------------------------
def get_forecast_json(warehouse_id: int):
    df = forecast_14_days(warehouse_id)
    return df.to_dict(orient='records')

if __name__ == '__main__':
    # Quick demo
    print(get_forecast_json(1))

