# Wildfire Frontend Endpoint Examples

These examples match the FastAPI schemas implemented through B11.3. For the
complete live contract, inspect `/docs` or `/openapi.json`.

## 1. Next Three Months: Default Mock

```text
POST /predict/forest-fire/next-3-months
Content-Type: application/json
```

```json
{
  "il": "Antalya",
  "start_year": 2026,
  "start_month": 6
}
```

Omitting `model_mode` selects mock mode. The response contains three monthly
results and representative fields such as:

```json
{
  "model_mode": "mock",
  "is_real_model_output": false,
  "prediction_persisted": false,
  "results": [
    {
      "il": "Antalya",
      "year": 2026,
      "month": 6,
      "feature_count": 48,
      "model_ready": false,
      "model_mode": "mock",
      "mock_wildfire_risk_score": 42.0,
      "mock_risk_category": "MOCK_ONLY",
      "is_real_model_output": false,
      "prediction_persisted": false
    }
  ]
}
```

The actual response has three result objects and includes drought and
duplicate-resolution fields.

## 2. Next Three Months: Real

```text
POST /predict/forest-fire/next-3-months
```

```json
{
  "il": "Antalya",
  "start_year": 2026,
  "start_month": 6,
  "model_mode": "real"
}
```

The backend must have:

```text
WILDFIRE_REAL_INFERENCE_ENABLED=true
```

Representative real monthly fields:

```json
{
  "model_ready": true,
  "model_mode": "real",
  "model_name": "LogisticRegression",
  "model_target": "Fire_Occurrence_1_0",
  "feature_count": 48,
  "threshold_used": 0.4,
  "wildfire_probability": 0.55359818,
  "wildfire_prediction_1_0": 1,
  "wildfire_risk_score": 55.36,
  "risk_category": "Yüksek Risk",
  "is_real_model_output": true,
  "prediction_persisted": false
}
```

The Antalya value is a verified example for June 2026, not a value to
hard-code in the frontend.

## 3. By Location: Real

```text
POST /predict/forest-fire/by-location
```

```json
{
  "latitude": 36.8841,
  "longitude": 30.7056,
  "start_year": 2026,
  "start_month": 6,
  "model_mode": "real"
}
```

Representative response structure:

```json
{
  "resolved_location": {
    "resolved_il": "Antalya",
    "latitude": 36.8841,
    "longitude": 30.7056,
    "distance_km": 0.0,
    "source": "city_coordinates"
  },
  "prediction": {
    "model_mode": "real",
    "is_real_model_output": true,
    "prediction_persisted": false,
    "results": ["three monthly real result objects"]
  }
}
```

The resolved coordinates are the selected nearest province-center coordinates.

## 4. By Address: Real

```text
POST /predict/forest-fire/by-address
```

```json
{
  "address": "Antalya Konyaaltı Gürsu Mahallesi",
  "start_year": 2026,
  "start_month": 6,
  "model_mode": "real"
}
```

Representative location metadata:

```json
{
  "resolved_location": {
    "input_type": "address",
    "input_address": "Antalya Konyaaltı Gürsu Mahallesi",
    "resolved_il": "Antalya",
    "source": "city_coordinates",
    "resolution_method": "province_name_match",
    "geocoded_exact_address": false,
    "used_city_center_coordinates": true
  }
}
```

The prediction section contains three monthly real results. This endpoint does
not perform exact address geocoding.

## 5. Map: Real

```text
POST /predict/forest-fire/map
```

```json
{
  "year": 2026,
  "month": 6,
  "include_unavailable": false,
  "model_mode": "real"
}
```

Representative response:

```json
{
  "year": 2026,
  "month": 6,
  "point_count": 12,
  "skipped_count": 1,
  "model_mode": "real",
  "is_real_model_output": true,
  "prediction_persisted": false,
  "points": [
    {
      "il": "Adana",
      "latitude": 37.0017,
      "longitude": 35.3289,
      "feature_count": 48,
      "wildfire_probability": 0.34369548,
      "wildfire_risk_score": 34.37,
      "risk_category": "Orta Risk",
      "model_mode": "real",
      "is_real_model_output": true,
      "prediction_persisted": false
    }
  ]
}
```

The counts and probability values are observations, not frontend constants.
Use each current response.

## 6. Availability

All available years and months:

```text
GET /predict/forest-fire/availability
```

City-level availability for one year:

```text
GET /predict/forest-fire/availability?year=2026
```

Representative year-specific city entry:

```json
{
  "il": "Antalya",
  "has_coordinates": true,
  "latitude": 36.8841,
  "longitude": 30.7056,
  "available_months": [6, 7, 8, 9],
  "has_drought_result": true
}
```

Use this response to enable or disable UI selections. Do not hard-code the
example values.

## 7. Real Mode Disabled

If the request contains:

```json
{
  "il": "Antalya",
  "start_year": 2026,
  "start_month": 6,
  "model_mode": "real"
}
```

while backend real inference is disabled, expect:

```text
HTTP 403
```

Representative error:

```json
{
  "detail": "Real wildfire model inference is disabled in backend configuration. Enable WILDFIRE_REAL_INFERENCE_ENABLED=true to use model_mode='real'."
}
```

Do not treat this response as mock output.

## 8. Invalid Model Mode

```json
{
  "il": "Antalya",
  "start_year": 2026,
  "start_month": 6,
  "model_mode": "invalid"
}
```

Expected:

```text
HTTP 422
```

## 9. No Data and No Fallback

```json
{
  "il": "Antalya",
  "start_year": 2099,
  "start_month": 6,
  "model_mode": "real"
}
```

Expected:

```text
HTTP 404
```

The backend does not fall back to 2025 or another available year.

## 10. Standalone Coordinate Resolution

```text
POST /location/resolve
```

```json
{
  "latitude": 36.8841,
  "longitude": 30.7056
}
```

## 11. Standalone Address Resolution

```text
POST /location/resolve-address
```

```json
{
  "address": "Antalya Konyaaltı Gürsu Mahallesi"
}
```

This returns province-level resolution metadata only. It does not return a
wildfire prediction.

