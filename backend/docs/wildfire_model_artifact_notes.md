# Wildfire Model Artifact Notes

Artifact set received on 2026-06-08:

- `lr_fire_risk_pipeline_with_drought.joblib`
- `lr_fire_risk_feature_columns_with_drought.json`
- `lr_fire_risk_interactions (1).py`
- `lr_fire_risk_meta_with_drought.json`

Metadata:

- model name: `LogisticRegression`
- target: `Fire_Occurrence_1_0`
- threshold: `0.4`
- feature count: `48`
- uses drought score: true
- uses interaction features: true
- training file: `ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx`

The B11.1 verification loader can explicitly load the artifact to validate its
interface. B11.2 adds controlled real inference inside `WildfireModelBox`,
with lazy loading and instance caching. Production endpoints still do not use
real mode; API mode selection is deferred to B11.3. The backend never trains
this model per request.

The artifact was saved with scikit-learn `1.6.1`. B11.1.1 aligns the backend
dependency to `scikit-learn==1.6.1`. A different runtime version is not
accepted for B11.2 even if the artifact loads with only an
`InconsistentVersionWarning`.

B11.2 may begin only after the runtime version check and artifact verification
both pass without compatibility warnings. B11.1.1 does not run real
inference.

Final inference preparation order:

1. Read the monthly DB feature row.
2. Merge `Kuraklik_Olasilik_Skoru` explicitly.
3. Generate the 9 artifact interaction features.
4. Order the result by the authoritative 48-column feature list.
5. Run the already-trained model in controlled `WildfireModelBox` real mode.

FastAPI endpoint activation remains deferred to B11.3.

`Kuraklik_Sentetik_Mi`, identifiers, targets, and optional land-cover/context
columns are excluded from ordered model input.
