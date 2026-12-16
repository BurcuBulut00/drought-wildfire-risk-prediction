# Integrated Drought and Wildfire Risk Assessment

Does an annual drought score help identify months when a province is likely to experience a wildfire? For our computer engineering capstone, we studied this question in Türkiye’s Aegean and Mediterranean regions and built a Turkish-language dashboard to explore the results.

The application retrieves **annual drought scores** from Supabase and runs a **logistic regression classifier** for each province and month. Users can compare three consecutive months, explore a provincial risk map and export a report for a selected month. Each month requires existing input data. The dashboard does not forecast weather or issue live fire alerts.

[Research and results](#research-and-results) · [Architecture](#architecture) · [Getting started](#getting-started) · [API reference](#api-reference)

## What the dashboard shows

| View | Data and behavior |
| --- | --- |
| Drought | Looks up an annual score by province and year. The monthly chart uses sample data. |
| Wildfire | Accepts a province, coordinates, or an address containing a province name. Coordinates select the nearest stored city. Address matching does not resolve a street location. |
| Map | Displays monthly API results with React Leaflet and OpenStreetMap tiles. The home page uses fixed example markers. |
| Integrated risk | Shows both component scores and their arithmetic mean for one month. The report uses predefined text and rules. |
| Export | Downloads the report as JSON or Markdown, or a CSV summary. |
| History, scenarios and explainability | Use [mock data](frontend/src/lib/mockData.ts). Feature importance values do not explain individual model predictions. |

## Research and results

The figures below come from our June 2026 thesis, *A Machine Learning-Based Decision Support System for Integrated Drought and Wildfire Risk Prediction in the Aegean and Mediterranean Regions of Türkiye*. The repository includes the web application and the saved wildfire pipeline. The training code, original datasets and evaluation splits are unavailable here, so these results cannot be independently reproduced from this checkout.

### Drought risk by basin and year

We combined basin water statistics, streamflow observations and NASA POWER climate data to identify years with critically low reservoir storage. We derived features for irrigation demand, seasonal flow, pressure on water reserves and deviations from typical rainfall and temperature.

To limit target leakage, we excluded the reservoir fill ratio and related variables used to define the outcome. We also tested how removing the year and a water reserve stability indicator affected logistic regression. The baseline used median imputation, standardization, balanced class weights and stratified five-fold cross-validation.

**Thesis Table 3.7** reports the following results. The dash indicates an unreported value.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logistic regression, clean baseline | 0.747 | 0.747 | 0.760 | 0.747 | 0.808 |
| Random forest | 0.7367 | — | 0.760 | 0.7455 | 0.8589 |
| CatBoost, expert configuration | 0.8078 | 0.8258 | 0.8400 | 0.8160 | 0.8790 |

CatBoost achieved the highest drought F1 and ROC-AUC in this comparison. The web API reads stored results and does not execute CatBoost or identify which model produced each stored score.

### Wildfire occurrence by province and month

We grouped fire records by province and month. A positive label means that at least one wildfire occurred, regardless of burned area. To connect these observations to the drought study, we mapped basin scores to provinces and assigned each annual score to the corresponding months. We then trained each classifier with and without that score alongside weather, soil moisture, vegetation and human activity features.

**Thesis Tables 4.8–4.10** compare the two feature sets for each classifier.

| Model | Drought score | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Logistic regression | Excluded | 0.721 | 0.296 | 0.667 | 0.409 | 0.781 |
| Logistic regression | Included | 0.729 | 0.306 | 0.680 | 0.421 | 0.780 |
| Random forest | Excluded | 0.848 | 0.437 | 0.187 | 0.260 | 0.787 |
| Random forest | Included | 0.852 | 0.462 | 0.193 | 0.271 | 0.800 |
| CatBoost | Excluded | 0.827 | 0.377 | 0.333 | 0.352 | 0.774 |
| CatBoost | Included | 0.834 | 0.421 | 0.353 | 0.382 | 0.789 |

Adding drought improved recall and F1 for all three classifiers. The effect varied by metric. Logistic regression recall rose from 66.7% to 68.0%, while ROC-AUC edged down from 0.781 to 0.780.

**Why logistic regression?** Random forest achieved the highest accuracy with drought included, yet detected only 19.3% of months with fires. We prioritized detecting more of those months. Logistic regression had the highest recall at the cost of low precision. Only 30.6% of the province-months it flagged had a recorded fire.

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] -->|JSON over HTTP| API[FastAPI]
    API --> R[Region and date metadata]
    API --> S[Risk and location services]
    DB[(Supabase)] -->|Coordinates and monthly features| S
    DB -->|Annual drought scores| D[Drought lookup]
    D --> S
    S --> F[Feature mapping and interactions]
    F --> M[Wildfire classifier or mock]
    M --> C[Monthly results]
    C --> API
    C --> I[Integrated score and report]
    D --> I
    I --> API
```

The TypeScript frontend uses TanStack Start and React for routing and rendering, Tailwind CSS for styling, and Recharts for charts. Its [API client](frontend/src/lib/api.ts) sends requests to FastAPI, which validates payloads with Pydantic. The Python services query Supabase and prepare model inputs with pandas and NumPy. Predictions are returned without writing them to the database.

## From stored observations to a risk score

1. **Look up drought conditions.** The service matches a province and year, checks that the stored score is finite and within 0–100, and divides it by 100 to produce `Kuraklik_Olasilik_Skoru`. No drought model runs during the request.
2. **Build the monthly input.** The service [maps database columns](backend/app/core/column_mapping.py) for weather, soil moisture, forest cover and human pressure. It adds the annual drought value and [derives interactions](backend/app/core/wildfire_interactions.py), including maximum temperature multiplied by `100 - RH2M`. It validates the features and orders them according to the [48-column manifest](backend/artifacts/wildfire/lr_fire_risk_feature_columns_with_drought.json).
3. **Score wildfire occurrence.** In real mode, the [model wrapper](backend/app/model_box/wildfire_model_box.py) calls the scikit-learn pipeline's `predict_proba`. A positive-class probability of at least **0.40** yields a positive decision. The displayed score is the probability multiplied by 100, rounded to two decimals.
4. **Combine the scores.** The [integration service](backend/app/services/prediction_service.py) validates the province and basin against the local region list, then selects the requested month from the three-month result. The mean of the annual drought and monthly wildfire scores falls into one of four bands, with boundaries at 25, 50 and 75.

The integrated score is a descriptive index. Drought already contributes to the wildfire model, so the two inputs overlap. The mean should not be interpreted as a calibrated probability of a joint event.

The [model metadata](backend/artifacts/wildfire/lr_fire_risk_meta_with_drought.json) identifies a class-balanced logistic regression with target `Fire_Occurrence_1_0` and names a 2013–2021 training workbook. The application uses the saved pipeline for inference. Its metadata does not establish that the artifact is the exact fitted instance evaluated in Table 4.8.

## Getting started

You can explore the API documentation, local metadata and sample views without database credentials. Predictions require the Supabase tables described in step 3.

Use two PowerShell terminals. The commands below assume Python 3.11 as a setup choice, Node.js 22.12 or later, npm and Git. Replace `REPOSITORY_URL` with the clone URL from GitHub. If you already have the source, start in the directory containing `backend` and `frontend`.

```powershell
git clone REPOSITORY_URL drought-wildfire-risk
cd drought-wildfire-risk
```

### 1. Start the API

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). The health and metadata routes work without Supabase. From the second terminal, check the running process with the following request.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The expected JSON body is defined in the [health route](backend/app/api/health_router.py).

```json
{
  "status": "ok",
  "service": "Environmental Risk Decision Support API"
}
```

This check does not access the database or load the classifier.

### 2. Start the dashboard

From the repository root in the second terminal, run the following commands on first setup.

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev -- --host localhost --port 5173 --strictPort
```

Open [localhost:5173](http://localhost:5173). This origin matches the API's CORS setting. If you change ports, update `FRONTEND_ORIGIN` in `backend/.env` or `VITE_API_BASE_URL` in `frontend/.env` as appropriate. Restart the affected servers after editing their environment files.

### 3. Enable data-backed views

**Full predictions require a populated Supabase project.** The repository contains no database migrations or full seed dataset. The small local CSV files cannot replace the following tables.

| Table | Required data |
| --- | --- |
| `drought_risk_results` | `id`, `il` (province), `year`, `drought_risk_score` and a nonempty `risk_category` for wildfire inference |
| `forest_fire_risk` | `il`, `year`, `month` and the monthly inputs in the [column mapping](backend/app/core/column_mapping.py) |
| `city_coordinates` | `id`, `il_adi`, `latitude` and `longitude` for location and availability queries |

In `backend`, copy `.env.example` to `.env` if it does not already exist. Set `SUPABASE_URL` and `SUPABASE_KEY` with read access to these tables. Keep credentials out of Git and all browser-visible `VITE_*` variables. The client reads `SUPABASE_KEY` even if `SUPABASE_ANON_KEY` is set.

- **Real inference** requires `WILDFIRE_REAL_INFERENCE_ENABLED=true` in `backend/.env`. Enable it only after verifying the source of the joblib file, since deserialization can execute code. Keep the pinned scikit-learn version (1.6.1). The frontend example sets `VITE_WILDFIRE_MODEL_MODE=real`. With the backend flag off, real requests return HTTP 403.
- **Mock wildfire mode** uses `VITE_WILDFIRE_MODEL_MODE=mock` for the wildfire and map views. It still fetches database inputs and returns a fixed mock score of 42. The integrated and export pages explicitly request real inference.

## API reference

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check API availability |
| GET | `/metadata/regions`, `/metadata/years`, `/metadata/months` | List local options. The static years 2020–2024 do not guarantee database coverage. |
| POST | `/location/resolve`, `/location/resolve-address` | Resolve coordinates or a province name in text |
| GET | `/predict/drought/availability`, `/predict/forest-fire/availability` | Inspect database coverage. Wildfire availability accepts a `year` query parameter. |
| POST | `/predict/drought/result` | Retrieve an annual result using `il` and `year` |
| POST | `/predict/forest-fire/next-3-months` | Score the start month and the next two months for a province |
| POST | `/predict/forest-fire/by-location`, `/predict/forest-fire/by-address` | Resolve a province and return the same three-month window |
| POST | `/predict/forest-fire/map` | Score available provinces for a single month |
| POST | `/predict/combined` | Return annual drought, monthly wildfire and integrated results |
| POST | `/report/generate` | Build a structured report with Markdown and plain text |

For example, submit this body to `POST /predict/combined` in Swagger UI. The province and basin match [regions.json](backend/app/data/regions.json). The date is illustrative and requires coverage for July through September 2024.

```json
{
  "province": "Antalya",
  "basin": "Antalya Havzası",
  "year": 2024,
  "month": 7,
  "model_mode": "real"
}
```

Inspect `drought.drought_risk_score`, `wildfire.wildfire_probability` and `integrated.integrated_risk_score` in the [response schema](backend/app/schemas/prediction_schema.py). A missing later month can cause a 404 even when July exists. A window starting in December also needs the next year's drought result. For a single month across provinces, use the map endpoint.

## Repository layout

```text
backend/
  app/
    main.py          FastAPI entry point and CORS configuration
    api/             HTTP routes
    schemas/         Pydantic request and response models
    services/        Data access, location matching, inference and reports
    core/            Settings, column mappings and interaction features
    model_box/       Model wrappers and artifact validation
    data/            Local region catalog and sample CSV files
  artifacts/wildfire/  Serialized pipeline, feature order and metadata
  scripts/           Artifact checks and inference diagnostics
  docs/              Development notes and integration audits
frontend/
  src/
    routes/          Dashboard pages
    components/      Shared controls, map and risk displays
    lib/             API client, display helpers and sample data
```

## Future improvements

1. Publish a versioned database schema and a small, redistributable dataset covering a complete three-month window.
2. Document data provenance and evaluate the classifier on held-out years, including calibration and the effect of the decision threshold.
3. Separate single-month scoring from the three-month workflow and replace simulated charts with traceable observations and model explanations.

## Contributors

**Beyza Aydoğmuş · Burcu Bulut · Neziha Beyazıt**

All three of us worked together on data preparation, feature engineering, model evaluation and application development. Each team member experimented with different classifiers. We compared the results together and chose the wildfire model based on the trade-off between missed fire months and false alarms.
