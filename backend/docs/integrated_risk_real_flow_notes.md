B17 — Integrated Risk Real Flow Notes

Overview

- /predict/combined now performs a read-only synthesis that uses:
  1. Stored drought result from `drought_risk_results` (via DroughtResultService)
  2. Real wildfire inference (via WildfirePredictionService with model_mode='real')

Important guarantees

- No new integrated ML model was trained or deployed.
- Integrated risk is a transparent rule-based synthesis of drought and wildfire scores.
- No database schema changes.
- No writes to Supabase.
- Predictions are not persisted by this flow.

Implementation details

- Backend: `backend/app/services/prediction_service.py` replaced the legacy mock overrides and now:
  - Reads stored drought result using `DroughtResultService.get_annual_drought_result(il, year)`.
  - Calls `WildfirePredictionService.predict_next_3_months_mock(il, start_year, start_month, model_mode)` with `model_mode` from request (default 'real').
  - Selects the monthly wildfire result matching the requested year/month.
  - Computes `integrated_risk_score = (drought_risk_score + wildfire_risk_score) / 2` and derives category, dominant driver, and interpretation text.
  - Returns a combined response with `drought`, `wildfire`, and `integrated` sections.

- Frontend:
  - `frontend/src/lib/api.ts` updated types for the combined response & request (added model_mode).
  - `/entegre` UI (`frontend/src/routes/entegre.tsx`) now calls `/predict/combined` with `model_mode: 'real'`, displays drought and wildfire panels, and a transparent integrated synthesis panel.

Operational notes

- Wildfire real inference must be enabled in backend config:
  - `WILDFIRE_REAL_INFERENCE_ENABLED=true`
- If real wildfire is requested but disabled, the API returns HTTP 403 with a clear message.

Next steps & limitations

- Report generation and export remain B18 work (disabled in UI).
- If the wildfire model artifacts or Supabase data are not available in the runtime, real inference will fail with appropriate HTTP errors (502/404) rather than silently falling back to mock.

Contact

- Implemented by Copilot CLI runtime in VS Code.
