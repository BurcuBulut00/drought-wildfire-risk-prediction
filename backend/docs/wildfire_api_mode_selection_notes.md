# Wildfire API Model Mode Selection

B11.3 adds controlled request-level model selection to:

- `POST /predict/forest-fire/next-3-months`
- `POST /predict/forest-fire/by-location`
- `POST /predict/forest-fire/by-address`
- `POST /predict/forest-fire/map`

## Safety Gates

The API default remains:

```json
{"model_mode": "mock"}
```

Real inference runs only when both conditions are true:

1. The request explicitly sends `"model_mode": "real"`.
2. `WILDFIRE_REAL_INFERENCE_ENABLED=true` is configured in the backend.

When real mode is requested while disabled, the API returns HTTP `403`. It
does not silently fall back to mock.

Invalid model-mode values return HTTP `422`.

## Response Modes

Mock responses preserve the existing mock-only fields and do not include real
risk fields.

Real responses include the trained Logistic Regression output:

- positive-class probability
- threshold-based binary prediction
- percentage risk score
- display risk category
- feature count `48`
- threshold `0.4`
- `prediction_persisted: false`

The display category is a probability band and is separate from the binary
threshold.

No prediction is written to Supabase or persisted elsewhere. The model is
already trained; no training or retraining occurs in the API.

`POST /predict/combined` and `POST /report/generate` are unchanged.
