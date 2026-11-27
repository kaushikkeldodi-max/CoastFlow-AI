'''Eta delay prediction utilities.

This module creates a synthetic dataset, trains an XGBoost regression model to predict
vessel ETA delay (in hours), saves the model with ``joblib`` and provides a ``predict``
function together with SHAP‑based feature importance.

The synthetic data respects a few intuitive relationships:
* Longer distance → larger delay
* Higher speed → smaller delay (up to a point)
* Bad weather (higher severity) and high port congestion increase delay
* Certain days of the week (e.g., Monday) and night‑time hours tend to be slower

The model is trained the first time the module is imported (if ``model.pkl`` does not
already exist) and thereafter the saved model is reused.
''' 

import os
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import shap
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "eta_model.pkl"
SHAP_PATH = BASE_DIR / "eta_shap_explainer.pkl"

RANDOM_STATE = 42
N_SAMPLES = 5000

# ---------------------------------------------------------------------------
# Synthetic data generation
# ---------------------------------------------------------------------------
def _generate_synthetic_data(n: int = N_SAMPLES, seed: int = RANDOM_STATE) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # Distance to port in nautical miles (10‑300)
    distance = rng.uniform(10, 300, n)
    # Current speed in knots (5‑25)
    speed = rng.uniform(5, 25, n)
    # Weather severity (0‑5, 0 = clear, 5 = severe)
    weather = rng.integers(0, 6, n)
    # Historical port congestion (0‑1, proportion of berths occupied)
    congestion = rng.beta(2, 2, n)  # tends to cluster around 0.5
    # Day of week (0 = Monday … 6 = Sunday)
    day_of_week = rng.integers(0, 7, n)
    # Time of day in hours (0‑23)
    hour_of_day = rng.integers(0, 24, n)

    # Base delay: distance / speed gives travel time in hours
    base_travel = distance / speed

    # Apply multipliers for weather and congestion
    weather_factor = 1 + (weather * 0.15)  # each severity point adds ~15%
    congestion_factor = 1 + (congestion * 0.25)  # up to +25%

    # Day‑of‑week effect (Mondays a bit slower, weekends faster)
    dow_factor = np.where(day_of_week == 0, 1.10, 1.0)  # Monday +10%
    # Night‑time effect (00‑06 hrs slower)
    night = (hour_of_day < 6)
    night_factor = np.where(night, 1.08, 1.0)  # +8% at night

    # Combine everything
    delay = base_travel * weather_factor * congestion_factor * dow_factor * night_factor

    # Add some noise (Gaussian, sd = 5% of delay)
    noise = rng.normal(0, delay * 0.05)
    delay += noise
    delay = np.clip(delay, 0, None)  # no negative delays

    df = pd.DataFrame({
        "distance_nm": distance,
        "speed_kn": speed,
        "weather_severity": weather,
        "port_congestion": congestion,
        "day_of_week": day_of_week,
        "hour_of_day": hour_of_day,
        "delay_hours": delay,
    })
    return df

# ---------------------------------------------------------------------------
# Model training / loading
# ---------------------------------------------------------------------------
def _train_and_save() -> None:
    df = _generate_synthetic_data()
    X = df.drop(columns=["delay_hours"])
    y = df["delay_hours"]
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE
    )

    model = xgb.XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )
    model.fit(X_train, y_train)
    preds = model.predict(X_val)
    mae = mean_absolute_error(y_val, preds)
    print(f"[eta_predictor] Validation MAE: {mae:.2f} hours")

    # Save model
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    # SHAP explainer (TreeExplainer is fast for XGBoost)
    explainer = shap.TreeExplainer(model)
    joblib.dump(explainer, SHAP_PATH)
    print(f"[eta_predictor] Model and SHAP explainer saved to {BASE_DIR}")

def _load_model():
    if not MODEL_PATH.exists():
        print("[eta_predictor] Model not found – training a new one…")
        _train_and_save()
    model = joblib.load(MODEL_PATH)
    explainer = joblib.load(SHAP_PATH)
    return model, explainer

# Load once at import time
_MODEL, _EXPLAINER = _load_model()

# ---------------------------------------------------------------------------
# Helper to build a deterministic feature vector from a vessel id
# ---------------------------------------------------------------------------
def _features_from_vessel_id(vessel_id: int) -> pd.DataFrame:
    """Create a reproducible feature set for the given ``vessel_id``.

    The function uses the vessel id as a seed so the same id always yields the same
    synthetic features – this is sufficient for a demo without a real database.
    """
    rng = np.random.default_rng(vessel_id)
    distance = rng.uniform(10, 300)          # nm
    speed = rng.uniform(5, 25)               # knots
    weather = rng.integers(0, 6)             # severity 0‑5
    congestion = rng.beta(2, 2)               # 0‑1
    day_of_week = rng.integers(0, 7)
    hour_of_day = rng.integers(0, 24)
    return pd.DataFrame({
        "distance_nm": [distance],
        "speed_kn": [speed],
        "weather_severity": [weather],
        "port_congestion": [congestion],
        "day_of_week": [day_of_week],
        "hour_of_day": [hour_of_day],
    })

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def predict_delay(vessel_id: int) -> dict:
    """Return a prediction dict for the supplied ``vessel_id``.

    The dict contains:
        * ``predicted_delay_hours`` – regression output
        * ``confidence_score`` – derived from the mean absolute SHAP value (higher = more
          certain). The score is scaled to the range 0‑1.
        * ``feature_importance`` – absolute SHAP values for each feature.
    """
    feats = _features_from_vessel_id(vessel_id)
    pred = float(_MODEL.predict(feats)[0])

    # SHAP values for the single observation
    shap_vals = _EXPLAINER.shap_values(feats)
    # For a single row, shap_vals is a 1‑D array
    shap_vals = shap_vals[0]
    # Absolute values give magnitude of impact
    abs_shap = np.abs(shap_vals)
    # Confidence: inverse of total magnitude (more magnitude = higher certainty)
    total_mag = abs_shap.sum()
    confidence = float(1.0 / (1.0 + total_mag))  # simple scaling to (0,1]

    feature_importance = {
        col: float(val) for col, val in zip(feats.columns, abs_shap)
    }

    return {
        "vessel_id": vessel_id,
        "predicted_delay_hours": pred,
        "confidence_score": confidence,
        "feature_importance": feature_importance,
    }

# ---------------------------------------------------------------------------
# Utility for debugging / offline use
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Quick sanity test
    example_id = 12345
    print(json.dumps(predict_delay(example_id), indent=2))

