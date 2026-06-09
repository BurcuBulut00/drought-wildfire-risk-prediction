# B15 Frontend UX and Backend Endpoint Coverage Audit

## Scope

This audit reflects the repository state after B13 and B14. It documents
current behavior only. No frontend route, backend endpoint, model, database,
or persistence behavior was changed during B15.

The frontend is a React 19 application built with TanStack Start/Router,
Vite, Tailwind CSS, Radix UI components, Recharts, and React Leaflet.

Frontend wildfire requests use:

```text
VITE_API_BASE_URL=http://localhost:8000
VITE_WILDFIRE_MODEL_MODE=real
```

The backend must also have:

```text
WILDFIRE_REAL_INFERENCE_ENABLED=true
```

Real requests are never silently downgraded to mock.

## Executive Summary

- `/yangin` and `/harita` are the only frontend pages currently connected to
  the trained 48-feature wildfire model.
- `/entegre` calls backend endpoints, but its combined wildfire output comes
  from the legacy mock `app/model_box/wildfire_box.py`, not the controlled
  real model in `wildfire_model_box.py`.
- `/report/generate` returns explicitly mock report content.
- `/kuraklik`, `/gecmis`, `/aciklanabilirlik`, and `/senaryo` use local
  deterministic mock data or handcrafted display calculations.
- `/disa-aktar` has no working export integration. It displays an API example
  for an endpoint that does not exist in the current backend.
- The recommended advisor demo is `/yangin` followed by `/harita`.
- Combined risk should be decided in B17. Report/export should be decided in
  B18.

## Frontend Route Coverage Matrix

| Frontend page/route | Current visible purpose | Current data source | Backend endpoint used | Real backend connected? | Uses real wildfire model? | Still static/mock? | Demo importance | Recommended action | Priority |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `/` | Platform introduction, model flow, Turkey risk preview | Static copy and built-in preview markers | None | No | No | Yes | Medium | Keep as landing page; clearly distinguish the static preview or replace it during B16 | P0 |
| `/kuraklik` | Annual basin drought prediction, drivers, history chart | `mockDroughtPrediction()` and `mockTimeSeries()` | None | No | Not applicable | Yes | Low until drought integration | Mark as demo/placeholder or postpone; do not present as a real drought model | P2 |
| `/yangin` | Province, address, or coordinate-based next-three-month wildfire prediction | Supabase-backed backend orchestration and trained LR artifact | `GET /predict/forest-fire/availability`; `POST /predict/forest-fire/next-3-months`; `POST /predict/forest-fire/by-location`; `POST /predict/forest-fire/by-address` | Yes | Yes | No, except optional explicit mock mode | High | Keep and polish for advisor demo | P0 |
| `/entegre` | Combined drought/wildfire risk assessment and report generation | Backend local files plus legacy mock model boxes; local mock fallback before response; static radar data | `POST /predict/combined`; `POST /report/generate` | Partial | No | Yes/partial | Medium, but risky | Do not present as real wildfire integration. Audit and decide in B17; report behavior in B18 | P1 |
| `/harita` | Province-level monthly wildfire risk distribution | Backend availability and real/mock map response | `GET /predict/forest-fire/availability`; `POST /predict/forest-fire/map` | Yes | Yes | No, except optional explicit mock mode | High | Keep and polish marker/popup/legend behavior for advisor demo | P0 |
| `/gecmis` | Historical fire, burned-area, and drought charts | `mockTimeSeries()` and hard-coded province tabs | None | No | No | Yes | Low | Postpone or label as illustrative until a historical-data contract exists | P2 |
| `/aciklanabilirlik` | Feature importance, regional comparison, and model confidence | `mockFeatureImportance()` and hard-coded 82% confidence | None | No | No | Yes | Low | Do not call this SHAP/model confidence in the advisor demo; postpone real explainability | P2 |
| `/senaryo` | What-if changes for temperature, rainfall, and drought stress | `mockFirePrediction()` plus a handcrafted linear delta formula | None | No | No | Yes | Low | Mark as conceptual/illustrative or postpone until a validated scenario method exists | P2 |
| `/disa-aktar` | CSV/PDF export and an API usage example | Static controls and hard-coded sample text | None | No | No | Yes | Low | Hide/mark unavailable until B18; remove the nonexistent API example during cleanup | P2 |

## Frontend Route Notes

### `/yangin`

Status: demo-ready with minor visual polish.

- Loads years, months, and provinces from availability.
- Supports province, province-level address, coordinate, and browser-location
  input.
- Sends `model_mode: "real"` by default through frontend configuration.
- Displays probability, score, category, binary decision, threshold, feature
  count, model flags, and persistence status.
- Handles `403`, `404`, `422`, `502`, and `500` without silent mock fallback.
- Optional mock mode remains available and is clearly labeled.

### `/harita`

Status: demo-ready with minor visual polish.

- Reuses the existing Leaflet/OpenStreetMap component.
- Loads year and month filters from availability.
- Uses backend map points instead of static points on the map route.
- Displays model fields in marker popups.
- Displays skipped province count and optional reasons.
- Restricts the visible active wildfire target to
  `Fire_Occurrence_1_0`.

### `/entegre`

Status: backend-connected but not real-wildfire-ready.

The page calls `/predict/combined`, but this must not be described as the B11
real wildfire model:

- `CombinedRiskPipeline` imports the legacy
  `app/model_box/wildfire_box.py`.
- That box returns fixed mock values and contains a TODO for real artifacts.
- `PredictionService` uses local JSON/CSV files.
- `_build_demo_results()` replaces model values using
  `MOCK_RISK_SCORE_BY_LABEL`.
- The page displays local mock predictions until the combined request
  succeeds.
- The driver radar uses hard-coded values.

The page also calls `/report/generate`, whose service explicitly returns a
mock report.

Decision: leave behavior unchanged in B15. Revisit combined orchestration in
B17 and report content in B18.

## Backend Endpoint Usage Matrix

| Backend endpoint | Purpose | Frontend currently uses it? | Page/component | Real/model behavior | Audience | Notes / risk | Recommended next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `GET /` | API status and links | No | None | No model | Developer/system | Useful for manual checks only | Keep internal |
| `GET /health` | Health check | No UI use; client helper exists | `getHealth()` is unused | No model | Developer/system | Not a normal user feature | Keep internal; optionally use for diagnostics later |
| `GET /docs` | Swagger UI | No | None | Documentation only | Developer | Must not be exposed as an application module | Keep internal |
| `GET /openapi.json` | OpenAPI schema | No | None | Documentation only | Developer/tooling | Generated by FastAPI | Keep internal |
| `GET /redoc` | ReDoc UI | No | None | Documentation only | Developer | Generated by FastAPI | Keep internal |
| `POST /location/resolve` | Resolve coordinates to nearest city | No direct UI call | Wrapped by `/by-location` | Read-only Supabase location lookup | Supporting/internal | Direct call is unnecessary for current prediction UX | Keep available; no frontend work needed |
| `POST /location/resolve-address` | Resolve typed address to province | No direct UI call | Wrapped by `/by-address` | Local province-level matching | Supporting/internal | Not exact geocoding | Keep available; no frontend work needed |
| `GET /predict/forest-fire/availability` | Available wildfire years, months, cities, and coordinates | Yes | `/yangin`, `/harita` | Read-only metadata; no inference | User-facing support | Response model says mock because it is metadata, not a prediction | Keep |
| `POST /predict/forest-fire/next-3-months` | Three monthly predictions for known province | Yes | `/yangin` | Controlled real or mock; real uses trained 48-feature LR pipeline | User-facing | Demo-critical | Keep and polish |
| `POST /predict/forest-fire/by-location` | Resolve coordinates and predict three months | Yes | `/yangin` | Controlled real or mock | User-facing | Coordinates are not persisted | Keep and polish |
| `POST /predict/forest-fire/by-address` | Resolve province-level address and predict three months | Yes | `/yangin` | Controlled real or mock | User-facing | Must not be described as exact geocoding | Keep and polish |
| `POST /predict/forest-fire/map` | Map-ready province points for one month | Yes | `/harita` | Controlled real or mock | User-facing | Demo-critical; may skip cities without coordinates | Keep and polish |
| `GET /metadata/regions` | Local-file region metadata | No page call; client helper exists | `getRegions()` is unused | Local JSON data | Legacy/support | Different data path from wildfire availability | Do not connect without a clear need |
| `GET /metadata/years` | Legacy local years | No page call; client helper exists | `getYears()` is unused | Hard-coded `2020-2024` | Legacy/support | Does not represent current wildfire availability | Avoid for wildfire UI |
| `GET /metadata/months` | Month names | No page call; client helper exists | `getMonths()` is unused | Static English month list | Legacy/support | Frontend already has Turkish display names | No action needed |
| `POST /predict/combined` | Combined drought/wildfire response | Yes | `/entegre` | Legacy local-file and mock model boxes; not B11 real wildfire inference | Future/decision needed | Page may look more authoritative than implementation | Decide and integrate in B17 |
| `POST /report/generate` | Generate a decision-support report object | Yes, only from `/entegre` | `/entegre` | Explicit mock report text | Future/decision needed | `/disa-aktar` does not use it | Decide and integrate in B18 |

## Endpoint Coverage Summary

### User-facing and connected to the real wildfire model

- `GET /predict/forest-fire/availability`
- `POST /predict/forest-fire/next-3-months`
- `POST /predict/forest-fire/by-location`
- `POST /predict/forest-fire/by-address`
- `POST /predict/forest-fire/map`

### Connected, but not real-wildfire-ready

- `POST /predict/combined`
- `POST /report/generate`

### Available but not directly used by frontend pages

- `GET /`
- `GET /health`
- `GET /docs`
- `GET /openapi.json`
- `GET /redoc`
- `POST /location/resolve`
- `POST /location/resolve-address`
- `GET /metadata/regions`
- `GET /metadata/years`
- `GET /metadata/months`

Direct location endpoint usage is not required because the prediction wrapper
endpoints already return resolved-location metadata.

## Static / Mock / Placeholder Frontend Findings

| File | Line/component | What it shows | Advisor demo impact | Recommended action | Priority |
| --- | --- | --- | --- | --- | --- |
| `src/routes/index.tsx` | `MapPlaceholder` around line 130 | Built-in static city markers when no backend points are passed | Medium: can be mistaken for current model output | Label the preview as illustrative or link directly to `/harita` in B16 | P0 |
| `src/routes/kuraklik.tsx` | `mockDroughtPrediction`, lines 44-47 | Deterministic local drought probability and class | High if opened and presented as real | Mark as placeholder or exclude from demo until drought backend integration | P1/P2 |
| `src/routes/kuraklik.tsx` | `mockTimeSeries`, line 51 | Synthetic historical drought chart | Medium | Label illustrative or postpone | P2 |
| `src/routes/kuraklik.tsx` | action buttons around lines 112-114 | Buttons without handlers | Medium: looks broken | Disable, remove, or mark coming soon in B16 | P0 |
| `src/routes/entegre.tsx` | mock fallback, lines 137-138 | Local mock drought/fire values before backend combined response | High | Add a clear legacy/demo warning or hide page from demo until B17 | P1 |
| `src/routes/entegre.tsx` | `radarData`, line 195 | Fixed comparison values unrelated to response | Medium | Label illustrative or connect only after B17 | P1 |
| `src/routes/entegre.tsx` | buttons around lines 368-369 | Buttons without handlers | Medium | Disable or mark coming soon in B16 | P0 |
| `src/routes/gecmis.tsx` | `ILLER_TAB`, line 32 | Hard-coded four provinces | Medium | Replace only after a historical data endpoint exists | P2 |
| `src/routes/gecmis.tsx` | `mockTimeSeries`, line 37 | Synthetic burned-area/fire/drought charts | High if presented as observed history | Hide from demo or label illustrative | P1 |
| `src/routes/gecmis.tsx` | date range button around line 64 | Non-interactive control | Low/medium | Disable or change to plain label | P2 |
| `src/routes/aciklanabilirlik.tsx` | `mockFeatureImportance`, lines 20-21 | Mock SHAP-like feature importance | High: explanation claims are scientifically sensitive | Do not present as real explainability; postpone | P1 |
| `src/routes/aciklanabilirlik.tsx` | buttons around lines 33-36 | Four buttons without handlers | Medium | Disable or mark coming soon | P0 |
| `src/routes/aciklanabilirlik.tsx` | `Progress value={82}` | Hard-coded model confidence | High if interpreted as validated confidence | Remove/label illustrative before demo | P1 |
| `src/routes/senaryo.tsx` | `mockFirePrediction`, line 38 | Mock baseline prediction | High if presented as model scenario analysis | Label conceptual or postpone | P1 |
| `src/routes/senaryo.tsx` | handcrafted `delta` formula | Unvalidated linear scenario adjustment | High | Do not present as scientific model response | P1 |
| `src/routes/disa-aktar.tsx` | `CSV_OPTS`, line 27 | Static export options | Medium | Connect only in B18 | P2 |
| `src/routes/disa-aktar.tsx` | `API_SAMPLE`, line 34 | Example for nonexistent `/api/v1/risk-summary` endpoint | High: misleading integration contract | Remove or replace with a real documented endpoint in B16/B18 | P0 |
| `src/routes/disa-aktar.tsx` | CSV/PDF buttons around lines 78 and 97 | Buttons without export handlers | High: visibly non-functional | Disable/mark coming soon until B18 | P0 |
| `src/components/layout/SideBar.tsx` | global region/year/month controls | Values come from `mockData`, not wildfire availability | Medium: can conflict visually with page-local real filters | Clarify scope or simplify sidebar in B16 | P0 |

## Navigation and Sidebar Audit

| Navigation label | Route exists? | Current status | Advisor demo recommendation |
| --- | --- | --- | --- |
| Ana Sayfa | Yes, `/` | Static platform introduction and static map preview | Show briefly, but do not treat preview markers as live |
| Kuraklık Riski | Yes, `/kuraklik` | Fully mock/local | Avoid or visibly label placeholder |
| Yangın Riski | Yes, `/yangin` | Real backend and real model connected | Primary demo page |
| Entegre Risk | Yes, `/entegre` | Backend-connected but legacy/mock combined logic | Avoid until B17 decision |
| Harita | Yes, `/harita` | Real backend and real model connected | Primary demo page |
| Geçmiş | Yes, `/gecmis` | Synthetic history | Avoid or label illustrative |
| Açıklanabilirlik | Yes, `/aciklanabilirlik` | Mock feature importance/confidence | Avoid until real explanation work |
| Senaryo Testi | Yes, `/senaryo` | Handcrafted scenario calculation | Avoid or label conceptual |
| Dışa Aktar | Yes, `/disa-aktar` | Non-functional export controls and invalid API example | Hide/mark coming soon until B18 |

The global sidebar has a separate set of mock-data-backed province, basin,
year, and month controls. `/yangin` and `/harita` correctly use their own
availability-backed controls, but showing both sets can confuse users about
which filter drives the result. This is a B16 UX cleanup candidate.

## Recommended Advisor Demo Flow

1. Confirm backend `.env` contains
   `WILDFIRE_REAL_INFERENCE_ENABLED=true`.
2. Open `/yangin`.
3. Keep or select:
   - province: `Antalya`
   - year: `2026`
   - month: `6`
   - model mode: `real`
4. Run the three-month prediction.
5. Show that the first result is approximately:
   - probability: `0.55359818`
   - risk score: `55.36`
   - category: `Yüksek Risk`
   - binary prediction: `1`
   - threshold: `0.4`
   - feature count: `48`
   - persisted: `false`
6. Briefly demonstrate address or coordinate resolution if useful.
7. Open `/harita`.
8. Select `2026`, month `6`, and real mode.
9. Show the province distribution and open the Antalya marker popup.
10. Explain that missing-coordinate cities can be skipped without failing the
    complete map.
11. State explicitly that predictions are not persisted.
12. Avoid `/entegre`, `/disa-aktar`, explainability, scenario, and historical
    pages unless their placeholder status is clearly disclosed.

## Demo Readiness

### `/yangin`

Ready for the core advisor demonstration. B16 should focus on small visual and
wording improvements, not behavior changes.

### `/harita`

Ready for the core advisor demonstration. B16 should focus on popup density,
legend clarity, loading transitions, and sidebar filter confusion.

### Other pages

Not ready to be presented as real model-backed features without qualification.

## Recommended Next Phases

### P0 - B16 Demo-critical polish

- Polish `/yangin` and `/harita` without changing API contracts.
- Make real/mock labels and non-persistence wording easy to see.
- Resolve the duplicate/global-sidebar filter confusion.
- Mark inactive buttons and modules as unavailable or coming soon.
- Replace or clearly label the static map preview on `/`.
- Remove the nonexistent API example from `/disa-aktar`.
- Keep `Fire_Occurrence_1_0` as the only active real wildfire target.

### P1 - B17 Combined endpoint decision

- Decide whether `/entegre` should remain a legacy demonstration or become a
  real integrated flow.
- If integrating, replace legacy `wildfire_box.py` usage with the controlled
  real wildfire orchestration.
- Define how annual drought and monthly wildfire outputs are aligned.
- Define response contracts before changing frontend claims.
- Do not reuse real wildfire field names for legacy mock values.

### P2 - B18 Report/export decision

- Decide whether `/report/generate` accepts and reports real wildfire output.
- Replace explicit mock report text only after the report contract is defined.
- Connect CSV/PDF controls only when real output formats are specified.
- Remove the fictional API sample or replace it with documented live routes.

### P3 - Repository formatting cleanup

- Fix project-wide CRLF/Prettier inconsistencies as a dedicated mechanical
  change.
- Keep this separate from feature work to avoid noisy diffs.

## Decision on Combined and Report Endpoints

### `/predict/combined`

Leave untouched for now.

It is connected to `/entegre`, but it is not connected to the trained B11
wildfire model. Updating it requires an explicit integration decision and
response-contract review in B17.

### `/report/generate`

Leave untouched for now.

It is connected from `/entegre`, but the backend deliberately returns mock
report content. Real report/export behavior should be designed in B18 after
the combined endpoint decision.

## Safety Confirmation

B15 did not:

- modify backend behavior or prediction logic
- modify the database schema
- write to Supabase
- persist predictions
- train or retrain a model
- change the backend default model mode
- remove mock mode
- modify `/predict/combined`
- modify `/report/generate`
- perform a frontend redesign
- add Copernicus, NASA, or external geocoding integration
