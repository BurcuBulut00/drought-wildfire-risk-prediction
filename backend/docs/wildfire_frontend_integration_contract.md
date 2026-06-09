# Wildfire Frontend Integration Contract

## Purpose

This document is the frontend contract for the wildfire endpoints implemented
through B11.3. It reflects the current FastAPI routes, Pydantic schemas, and
service behavior.

Real wildfire inference is available but controlled:

- API requests default to `mock`.
- Real inference requires an explicit `"model_mode": "real"` request.
- The backend must also have `WILDFIRE_REAL_INFERENCE_ENABLED=true`.
- Predictions are not persisted.
- The API does not write prediction results to Supabase.

Use the backend URL configured for the frontend, such as
`http://localhost:8000`. Send JSON requests with
`Content-Type: application/json`.

## Supported Location Inputs

### Option A: Coordinate or Current Location

Use:

```text
POST /predict/forest-fire/by-location
```

Request fields:

| Field | Type | Rules |
| --- | --- | --- |
| `latitude` | number | `-90` through `90` |
| `longitude` | number | `-180` through `180` |
| `start_year` | integer | `2000` through `2100` |
| `start_month` | integer | `1` through `12` |
| `model_mode` | `"mock"` or `"real"` | Optional; defaults to `"mock"` |

The backend resolves the nearest province using the local
`city_coordinates` table, then prepares three monthly predictions starting
with the requested month.

The response contains:

- `resolved_location.resolved_il`
- resolved province-center `latitude` and `longitude`
- `distance_km`
- `source: "city_coordinates"`
- `prediction`, using the same structure as the province endpoint

### Option B: Typed Address

Use:

```text
POST /predict/forest-fire/by-address
```

Request fields:

| Field | Type | Rules |
| --- | --- | --- |
| `address` | string | Non-empty; maximum 300 characters |
| `start_year` | integer | `2000` through `2100` |
| `start_month` | integer | `1` through `12` |
| `model_mode` | `"mock"` or `"real"` | Optional; defaults to `"mock"` |

Address resolution is province-level local matching. It is not external or
exact address geocoding.

For example:

```text
Antalya Konyaaltı Gürsu Mahallesi
```

is resolved to the province `Antalya` using local `city_coordinates` data.
The returned latitude and longitude are province-center coordinates, not the
exact address coordinates.

Important response flags:

- `resolution_method: "province_name_match"`
- `geocoded_exact_address: false`
- `used_city_center_coordinates: true`

### Option C: Known Province

If the frontend already knows the province, use:

```text
POST /predict/forest-fire/next-3-months
```

Request fields:

| Field | Type | Rules |
| --- | --- | --- |
| `il` | string | Non-empty province name |
| `start_year` | integer | `2000` through `2100` |
| `start_month` | integer | `1` through `12` |
| `model_mode` | `"mock"` or `"real"` | Optional; defaults to `"mock"` |

The endpoint returns the requested month and the following two months. Year
boundaries are handled by the backend.

## Model Mode Rules

| Request | Backend configuration | Result |
| --- | --- | --- |
| `model_mode` omitted | Any | Mock |
| `"model_mode": "mock"` | Any | Mock |
| `"model_mode": "real"` | `WILDFIRE_REAL_INFERENCE_ENABLED=false` | HTTP `403` |
| `"model_mode": "real"` | `WILDFIRE_REAL_INFERENCE_ENABLED=true` | Real inference |
| Any other value | Any | HTTP `422` |

The backend does not silently replace an explicitly requested real result with
a mock result.

Recommended frontend policy:

- Use `"model_mode": "mock"` during development and safe demonstrations.
- Use `"model_mode": "real"` for the thesis real-model demonstration only
  when the backend administrator has enabled real inference.
- Do not make real mode the frontend default in B12.

## Monthly Prediction Response

All monthly results include:

- `il`
- `year`
- `month`
- `drought_risk_score`
- `drought_risk_category`
- `kuraklik_olasilik_skoru`
- `kuraklik_sentetik_mi` (currently `0` response metadata)
- `feature_count` (currently `48`)
- `duplicate_count`
- `duplicate_resolution`
- `model_ready`
- `model_mode`
- `is_real_model_output`
- `prediction_persisted` (currently always `false`)

Mock-only fields:

- `mock_wildfire_risk_score`
- `mock_risk_category`
- `message`

Real-only fields:

- `model_name`
- `model_target`
- `threshold_used`
- `wildfire_probability`
- `wildfire_prediction_1_0`
- `wildfire_risk_score`
- `risk_category`

Frontend code should branch on `model_mode` or `is_real_model_output`. It
should not expect mock fields in real results or real fields in mock results.

## Interpreting Real Outputs

| Field | Meaning |
| --- | --- |
| `wildfire_probability` | Logistic Regression positive-class probability, from `0` to `1` |
| `wildfire_risk_score` | `wildfire_probability * 100` |
| `wildfire_prediction_1_0` | Binary class using threshold `0.4` |
| `threshold_used` | Current artifact threshold, `0.4` |
| `risk_category` | Human-readable probability display band |
| `prediction_persisted` | Always `false` in the current phase |

Display bands:

| Probability | Category |
| --- | --- |
| `[0.00, 0.25)` | `Düşük Risk` |
| `[0.25, 0.50)` | `Orta Risk` |
| `[0.50, 0.75)` | `Yüksek Risk` |
| `[0.75, 1.00]` | `Kritik Risk` |

`risk_category` and `wildfire_prediction_1_0` are related but not identical.
The category uses display bands; the binary prediction uses the model
threshold `0.4`.

## Map Layer

Use:

```text
POST /predict/forest-fire/map
```

Request fields:

| Field | Type | Rules |
| --- | --- | --- |
| `year` | integer | `2000` through `2100` |
| `month` | integer | `1` through `12` |
| `include_unavailable` | boolean | Optional; defaults to `false` |
| `model_mode` | `"mock"` or `"real"` | Optional; defaults to `"mock"` |

The response contains:

- `point_count`
- `skipped_count`
- `points`
- optional `skipped` details
- top-level model-mode flags

Each point contains province `latitude` and `longitude`, drought fields,
duplicate metadata, and either mock or real wildfire output fields.

When `include_unavailable` is `false`, skipped details are omitted from the
`skipped` list, but `skipped_count` still reports the count.

## Availability

Use:

```text
GET /predict/forest-fire/availability
GET /predict/forest-fire/availability?year=2026
```

Without `year`, the response provides:

- `available_years`
- `available_months_by_year`
- no per-city list

With `year`, the response also provides:

- `selected_year`
- `available_city_count`
- `cities`
- each city's `available_months`
- `has_coordinates`
- optional `latitude` and `longitude`
- `has_drought_result`

The frontend should use this endpoint to populate year/month controls and
decide which map options are available.

Read-only observation on June 9, 2026:

- available years: `2025`, `2026`
- 2026 months: `6`, `7`, `8`, `9`
- 2026 available cities: `13`
- coordinate-ready cities: `12`
- `Usak` had `has_coordinates: false`

These values are dynamic. Do not hard-code months, cities, or map point
counts. Always use the current availability response.

The availability response currently contains `model_mode: "mock"` because it
is read-only metadata, not a model prediction request.

## Standalone Location Resolution

These endpoints can be used independently when the UI needs to preview a
resolved province before requesting predictions.

### Coordinate Resolution

```text
POST /location/resolve
```

Request:

```json
{
  "latitude": 36.8841,
  "longitude": 30.7056
}
```

Response fields:

- `id`
- `il_adi`
- `latitude`
- `longitude`
- `distance_km`
- `source`

### Address Resolution

```text
POST /location/resolve-address
```

Request:

```json
{
  "address": "Antalya Konyaaltı Gürsu Mahallesi"
}
```

This is province-name matching against local data. It is not exact address
geocoding.

## Recommended Frontend Flow

1. On page load, call `GET /predict/forest-fire/availability`.
2. Populate year and month controls from `available_years` and
   `available_months_by_year`.
3. Let the user select one input method:
   - coordinate/current-location mode
   - address mode
   - known-province mode
4. Select model mode:
   - mock for development/demo safety
   - real only for an enabled thesis real-model demonstration
5. Call the matching prediction endpoint.
6. Display results according to `model_mode`.

For mock results, display:

- a clear mock-result warning
- `feature_count`
- mock risk value/category

For real results, display:

- `wildfire_risk_score`
- `risk_category`
- `wildfire_probability`
- `wildfire_prediction_1_0`
- `threshold_used`

## Error Handling

| HTTP status | Frontend meaning |
| --- | --- |
| `403` | Real inference was requested but is disabled; switch to mock or ask an administrator to enable it |
| `404` | No matching location/data/year/month; no year fallback is performed |
| `422` | Invalid coordinate, month, year, empty input, or invalid model mode |
| `502` | Supabase read, model artifact, or model inference problem |
| `500` | Unexpected backend error |

Frontend error messages should use the backend JSON `detail` field when
available.

## Do Not Use Yet

- `/predict/combined` was not updated to use B11.3 real wildfire outputs.
- `/report/generate` was not updated to use B11.3 real wildfire outputs.
- Do not assume generated reports contain real wildfire scores.
- Do not build UI behavior that depends on prediction persistence.
- Do not hard-code available months, cities, or map point counts.
- Do not interpret province-level address matching as exact geocoding.

