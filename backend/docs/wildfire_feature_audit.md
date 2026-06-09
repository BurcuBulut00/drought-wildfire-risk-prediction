# Wildfire Feature Coverage Audit

Audit updated: 2026-06-09

## B5.3 Artifact Alignment

The backend feature preparation order is now authoritative and comes from
`lr_fire_risk_feature_columns_with_drought.json`.

The trained artifact metadata declares:

- model: `LogisticRegression`
- target: `Fire_Occurrence_1_0`
- threshold: `0.4`
- selected feature set: `With_Drought_Score`
- expected feature count: `48`
- drought score used: yes
- interaction features used: yes

The model-ready input contains 39 base features followed by 9 generated
interaction features. `Kuraklik_Olasilik_Skoru` is the only required external
drought feature.

`Kuraklik_Sentetik_Mi`, `IL`, `YEAR`, and `MONTH` are not model inputs.

## Interaction Features

The backend applies the same formulas as the supplied training helper:

- `Low_Humidity_Signal`
- `T2M_MAX_x_LowHumidity`
- `Wind_x_LowHumidity`
- `T2M_MAX_x_WS10M`
- `DroughtScore_x_FireSeason`
- `GWETTOP_Anomaly_x_T2M_MAX`
- `Lag1_GWETTOP_Anomaly_x_T2M_MAX`
- `HumanPressure_x_FireSeason`
- `HotDryMonths_x_DroughtScore`

Missing or invalid source values are not imputed or fabricated.

## DB Coverage

The audited Supabase rows currently contain 58 raw columns and map 38 base
features from `forest_fire_risk`. The drought score is merged explicitly,
then the 9 interaction features are generated and ordered according to the
48-column artifact list.

The read-only audit covers:

- Antalya / 2026 / 6
- Antalya / 2026 / 7
- Izmir / 2026 / 6
- Mugla / 2026 / 6
- Adana / 2026 / 6

Expected successful output for each sample:

- mapped DB feature count: `38`
- interaction feature count: `9`
- ordered model feature count: `48`
- missing required features after drought merge: none
- duplicate resolution: `selected_latest_by_id`
- unmapped DB columns: none

## Exclusions

Target/output columns are not included in model input.

The following optional DB/context columns are also excluded:

- `BROADLEA`
- `CONIFER`
- `MIXED`
- `SCLEROPH`
- `TRANSIT`
- `OTHERNATLC`
- `AGRIAREAS`
- `ARTIFSURF`
- `OTHERLC`
- `PERCNA2K`

Their absence does not block model preparation. They are not imputed,
fabricated, or filled with zero. They are present in the current audited DB
rows, but remain excluded from ordered model input.

## Runtime Scope

This phase only aligns feature preparation. It does not load the joblib
artifact, run real inference, train a model, persist predictions, or write to
Supabase. Existing wildfire endpoints remain mock-only.
