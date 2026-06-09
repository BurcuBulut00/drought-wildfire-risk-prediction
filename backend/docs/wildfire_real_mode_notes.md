# Wildfire Controlled Real Mode

B11.2 adds a controlled `real` mode inside `WildfireModelBox`.

## Runtime Behavior

- The already-trained joblib pipeline is loaded lazily on the first real
  prediction.
- The loaded pipeline is cached on the model-box instance.
- No model training or retraining occurs.
- Input is prepared as exactly 48 numeric features in artifact order.
- Real mode calls `predict_proba` and reads the probability for class `1`.
- The binary prediction uses threshold `0.4`.
- Predictions are not persisted.

The real mode result includes probability, binary prediction, percentage risk
score, and a display category.

Display categories:

- `[0.00, 0.25)`: `Düşük Risk`
- `[0.25, 0.50)`: `Orta Risk`
- `[0.50, 0.75)`: `Yüksek Risk`
- `[0.75, 1.00]`: `Kritik Risk`

These bands are presentation labels. They do not replace or alter the model's
binary threshold.

## API Boundary

B11.3 exposes controlled request-level selection. API requests still default
to mock. Real mode requires both an explicit `"model_mode": "real"` request
and `WILDFIRE_REAL_INFERENCE_ENABLED=true`; otherwise the backend returns
HTTP `403` without falling back to mock.
