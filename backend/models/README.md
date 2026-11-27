# ML Models Directory

This directory stores trained machine learning model artifacts, encoders, and configuration files for CoastFlow AI.

## Supported Model Categories

1. **Vessel Trajectory & Destination Prediction**:
   - Models forecasting vessel path extrapolation, anomaly detection, and course deviations.
   - Example formats: `trajectory_predictor_v1.onnx`, `trajectory_predictor_v1.pt`

2. **ETA (Estimated Time of Arrival) Forecasting**:
   - Gradient boosted trees (XGBoost/LightGBM) or neural models for port arrival time prediction.
   - Example formats: `eta_model_xgboost.json`, `eta_scaler.pkl`

3. **Coastal Flow & Hydrodynamic Current Estimators**:
   - ML surrogate models approximating tidal streams and shallow water coastal flow vectors from vessel drift deviations.
   - Example formats: `coastal_drift_surrogate.pt`

## Guidelines

- Large binary model weights (`*.pt`, `*.onnx`, `*.bin`, `*.pkl`) are excluded from git tracking via `.gitignore`.
- Version your production model weights using remote object storage (e.g., S3 / GCS / MLflow / DVC) and download or mount them here during deployment.
- Maintain a model metadata manifest (`model_manifest.json`) in this directory documenting input/output tensors, training dates, and performance metrics.

