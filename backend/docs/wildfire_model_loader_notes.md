# Wildfire Model Artifact Loader

## Artifact Directory

The B11.1 loader expects these files under `backend/artifacts/wildfire/`:

- `lr_fire_risk_pipeline_with_drought.joblib`
- `lr_fire_risk_feature_columns_with_drought.json`
- `lr_fire_risk_meta_with_drought.json`

The directory and filenames can be overridden through the optional
`WILDFIRE_MODEL_*` environment settings.

## Validation Scope

B11.1 verifies:

- all required artifact files exist
- the feature JSON contains exactly 48 strings
- the feature names and order exactly match `WILDFIRE_FEATURE_COLUMNS`
- metadata matches the backend model constants
- the joblib artifact can be loaded explicitly
- the loaded pipeline provides `predict_proba`
- pipeline step names and compatibility warnings are reported when available

Expected metadata:

- model: `LogisticRegression`
- target: `Fire_Occurrence_1_0`
- threshold: `0.4`
- feature count: `48`
- drought score used: true
- interaction features used: true

## Runtime Boundary

Artifact loading is not performed during module import or FastAPI startup.
The B7/B8/B9/B10 request flow does not use this loader and remains mock-only.

B11.1 does not call `predict` or `predict_proba`, compute a real wildfire
probability, persist predictions, query Supabase, or train a model.

B11.2 adds a controlled model-box real mode. The already-trained model is
loaded lazily on first real use and cached on that model-box instance.
B11.3 exposes it through guarded API mode selection while keeping mock as the
default.

## B11.1.1 Runtime Compatibility

The artifact was persisted with scikit-learn `1.6.1`. B11.1.1 pins the
backend dependency to:

```text
scikit-learn==1.6.1
```

Loading under a different scikit-learn version may succeed while emitting
`InconsistentVersionWarning`, but that state is treated as a validation
failure and is not accepted for B11.2.

B11.1.1 does not call `predict` or `predict_proba` and does not run real
inference. B11.2 may start only after both commands pass without an
`InconsistentVersionWarning`:

```text
python scripts/check_runtime_ml_versions.py
python scripts/verify_wildfire_model_artifacts.py
```
