# Integrated Drought and Wildfire Risk Assessment

Does an annual drought score help identify months when a province is likely to experience a wildfire? For our computer engineering capstone, we studied this question in Türkiye’s Aegean and Mediterranean regions and built a Turkish-language dashboard to explore the results.

The application retrieves **annual drought scores** from Supabase and runs a **logistic regression classifier** for each province and month. Users can compare three consecutive months, explore a provincial risk map and export a report for a selected month. Each month requires existing input data. The dashboard does not forecast weather or issue live fire alerts.

[Research and results](#research-and-results) · [Architecture](#architecture) · [Model training](#model-training) · [Getting started](#getting-started) · [API reference](#api-reference)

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

The figures below come from our June 2026 thesis, *A Machine Learning-Based Decision Support System for Integrated Drought and Wildfire Risk Prediction in the Aegean and Mediterranean Regions of Türkiye*.

The repository includes the web application, the saved wildfire inference pipeline and selected training and evaluation experiments under [ml_training/](ml_training/).

The datasets used in the thesis are not distributed with this repository because they were constructed from third-party data sources whose redistribution conditions must be respected.

The reported metrics are thesis results, not a fresh benchmark of every script in this repository. Some historical experiments are retained or reconstructed from their documented configurations. The original training script for the final wildfire comparison and the original drought random forest training script are not included. The original processed training datasets are also not distributed. Therefore, a fresh checkout does not support end-to-end reproduction of the reported thesis results without separately obtaining and preparing the required data.

### Drought risk by basin and year

We combined basin water statistics, streamflow observations and NASA POWER climate data to identify years with critically low reservoir storage. We derived features for irrigation demand, seasonal flow, pressure on water reserves and deviations from typical rainfall and temperature.

To limit target leakage, we excluded the reservoir fill ratio and related variables used to define the outcome. We also tested how removing the year and a water reserve stability indicator affected logistic regression.

The baseline used median imputation, standardization, balanced class weights and stratified five-fold cross-validation.

**Thesis Table 3.7** reports the following results. The dash indicates an unreported value.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression, clean baseline | 0.747 | 0.747 | 0.760 | 0.747 | 0.808 |
| Random Forest | 0.7367 | — | 0.760 | 0.7455 | 0.8589 |
| CatBoost, expert configuration | 0.8078 | 0.8258 | 0.8400 | 0.8160 | 0.8790 |

CatBoost achieved the highest drought F1 and ROC-AUC in this comparison. The web API reads stored results and does not execute CatBoost or identify which model produced each stored score.

### Wildfire occurrence by province and month

We grouped fire records by province and month. A positive label means that at least one wildfire occurred, regardless of burned area.

To connect these observations to the drought study, we mapped basin scores to provinces and assigned each annual score to the corresponding months. We then trained each classifier with and without that score alongside weather, soil moisture, vegetation and human activity features.

**Thesis Tables 4.8–4.10** compare the two feature sets for each classifier.

| Model | Drought score | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | Excluded | 0.721 | 0.296 | 0.667 | 0.409 | 0.781 |
| Logistic Regression | Included | 0.729 | 0.306 | 0.680 | 0.421 | 0.780 |
| Random Forest | Excluded | 0.848 | 0.437 | 0.187 | 0.260 | 0.787 |
| Random Forest | Included | 0.852 | 0.462 | 0.193 | 0.271 | 0.800 |
| CatBoost | Excluded | 0.827 | 0.377 | 0.333 | 0.352 | 0.774 |
| CatBoost | Included | 0.834 | 0.421 | 0.353 | 0.382 | 0.789 |

Adding drought improved recall and F1 for all three classifiers. The effect varied by metric. Logistic regression recall rose from 66.7% to 68.0%, while ROC-AUC decreased slightly from 0.781 to 0.780.

**Why Logistic Regression?**

Random Forest achieved the highest accuracy with drought included, yet detected only 19.3% of months with fires. We prioritized detecting more of those months.

Logistic Regression had the highest recall at the cost of low precision. Its reported precision was 30.6%, illustrating the trade-off between missed fire events and false alarms.

## Architecture

```mermaid
flowchart LR
    UI[React Dashboard] -->|JSON over HTTP| API[FastAPI]
    API --> R[Region and Date Metadata]
    API --> S[Risk and Location Services]
    DB[(Supabase)] -->|Coordinates and Monthly Features| S
    DB -->|Annual Drought Scores| D[Drought Lookup]
    D --> S
    S --> F[Feature Mapping and Interactions]
    F --> M[Wildfire Classifier or Mock]
    M --> C[Monthly Results]
    C --> API
    C --> I[Integrated Score and Report]
    D --> I
    I --> API
```

The TypeScript frontend uses TanStack Start and React for routing and rendering, Tailwind CSS for styling, and Recharts for charts.

Its [API client](frontend/src/lib/api.ts) sends requests to FastAPI, which validates payloads with Pydantic. The Python services query Supabase and prepare model inputs with pandas and NumPy.

Predictions are returned without writing them to the database.

### Technology stack

| Component | Technologies |
| --- | --- |
| Frontend | React, TypeScript, TanStack Start, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Machine Learning | Scikit-learn, CatBoost, Optuna |
| Data Processing | Pandas, NumPy, OpenPyXL |
| Database | Supabase |
| Visualization | Recharts, React Leaflet, OpenStreetMap |
| Model Serialization | Joblib |

## From stored observations to a risk score

1. **Look up drought conditions:** The service matches a province and year, checks that the stored score is finite and within 0–100, and divides it by 100 to produce `Kuraklik_Olasilik_Skoru`. No drought model runs during the request.

2. **Build the monthly input:** The service [maps database columns](backend/app/core/column_mapping.py) for weather, soil moisture, forest cover and human pressure. It adds the annual drought value and [derives interactions](backend/app/core/wildfire_interactions.py). Features are ordered according to the [48-column manifest](backend/artifacts/wildfire/lr_fire_risk_feature_columns_with_drought.json).

3. **Score wildfire occurrence:** In real mode, the [model wrapper](backend/app/model_box/wildfire_model_box.py) calls the scikit-learn pipeline's `predict_proba`. A positive-class probability of at least **0.40** yields a positive decision. The displayed score is the probability multiplied by 100, rounded to two decimals.

4. **Combine the scores:** The [integration service](backend/app/services/prediction_service.py) validates the province and basin against the local region list, then selects the requested month from the three-month result. The mean of the annual drought and monthly wildfire scores falls into one of four bands, with boundaries at 25, 50 and 75.

The integrated score is a descriptive index. Drought already contributes to the wildfire model, so the two inputs overlap. The mean should not be interpreted as a calibrated probability of a joint event.

The [model metadata](backend/artifacts/wildfire/lr_fire_risk_meta_with_drought.json) identifies a class-balanced Logistic Regression model with target `Fire_Occurrence_1_0` and names a 2013–2021 training workbook.

The application uses the saved pipeline for inference. Its metadata does not establish that the artifact is the exact fitted instance evaluated in Thesis Table 4.8.

## Model training

The offline research experiments are separate from the web application.

When the required processed Excel datasets are supplied locally, the scripts train models and report evaluation metrics in the terminal. They do not retrain the deployed model, populate Supabase or export a replacement inference artifact.

### Training data availability

The original and processed datasets used for model training are intentionally excluded from the repository. They consolidate data from third-party sources, and we have not established the permissions needed to redistribute the resulting workbooks publicly.

The table below describes the research datasets used in the thesis (2013–2021), not files supplied in this repository. Counts are before experiment-specific filtering.

| Dataset | Unit | Rows | Columns | Target |
| --- | --- | ---: | ---: | --- |
| Drought dataset | Basin-year (11 basins) | 99 | 60 | `F12_Critical_Fill_Risk_1_0` |
| Wildfire dataset | Province-month (12 provinces) | 1,296 | 60 | `Fire_Occurrence_1_0` |

The drought dataset contains 50 positive and 49 negative labels.

The wildfire dataset contains:

- 1,032 labeled observations
- 150 positive observations
- 882 negative observations
- 264 observations with missing target labels

The wildfire training scripts exclude observations with missing target labels.

### Data sources

The thesis describes the source layers and processing methods in Sections 3.2 and 4.2–4.5.

The main data sources and feature groups include:

- Official basin-level water statistics
- Streamflow observations
- NASA POWER meteorological data
- EFFIS-based wildfire records
- GLDAS soil moisture data
- Vegetation and land-cover features
- Topographic features
- Derived hydro-climatic indicators

The research workbooks were constructed by processing and merging these source layers. To reproduce the experiments, users must obtain the underlying data through the original providers and prepare compatible datasets in accordance with the applicable terms.

Exact source versions, retrieval details and redistribution rights have not been fully documented in this repository.

### Drought model experiments

The drought training scripts are available under [ml_training/drought/](ml_training/drought/).

#### Logistic Regression

| Experiment | Description |
| --- | --- |
| `with_year_and_f13.py` | Baseline configuration including Year and F13 |
| `exclude_year_only.py` | Feature exclusion experiment removing Year |
| `exclude_year_and_f13.py` | Clean baseline excluding Year and F13 |

The first two configurations are reconstructed from the documented experimental settings.

#### CatBoost

| Experiment | Description |
| --- | --- |
| `exclude_year_only.py` | CatBoost experiment excluding Year |
| `exclude_year_and_f13.py` | CatBoost experiment excluding Year and F13 |
| `expert_top15_lag_weights.py` | Expert configuration with top-15 feature selection, lag features and class weighting |

### Wildfire model experiments

The wildfire training scripts are available under [ml_training/wildfire/](ml_training/wildfire/).

#### Logistic Regression

| Experiment | Description |
| --- | --- |
| `temporal_baseline.py` | Baseline with temporal train-test separation |
| `temporal_threshold_035.py` | Modified feature configuration and 0.35 decision threshold |

#### CatBoost

| Experiment | Description |
| --- | --- |
| `temporal_threshold_035.py` | Temporal CatBoost experiment |
| `optuna_f1_threshold.py` | Hyperparameter optimization and F1-oriented threshold selection |
| `optuna_f2_threshold.py` | Recall-oriented threshold selection using the F2 score |
| `threshold_sweep.py` | Evaluation of different decision thresholds |

#### Model comparison

`compare_models_with_without_drought.py` evaluates the following configurations with and without the drought probability score:

- Logistic Regression
- Random Forest
- CatBoost
- CatBoost with Random Forest-based feature selection

The comparison uses stratified five-fold cross-validation.

#### Drought and wildfire integration

`integrate_drought_scores.py` contains a reusable preprocessing function that:

1. Receives annual drought probability scores.
2. Maps basin-level information to provinces.
3. Aggregates scores at the province-year level.
4. Merges annual drought scores with monthly wildfire observations.
5. Handles missing scores using the historical experiment's imputation logic.

The function expects the drought DataFrame, an aligned array of drought probabilities and a wildfire DataFrame as inputs.

The merged wildfire dataset is not supplied. This function can help integrate drought scores when the necessary data and aligned probabilities have been obtained and prepared separately.

### Run model training

**Data prerequisite:** The training scripts cannot run from a fresh checkout alone. If you have authorized access to compatible processed datasets, place them in the following local paths expected by the scripts:

- `ml_training/datasets/drought_dataset/final_dataset_english_columns.xlsx`
- `ml_training/datasets/wildfire_dataset/ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx`

These paths refer to local, untracked files. The `datasets/` directory is not part of the public repository. Do not commit these workbooks.

Once the datasets have been obtained and prepared, create a separate Python environment from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ml_training/requirements.txt
```

Run a drought Logistic Regression experiment:

```powershell
.\.venv\Scripts\python.exe ml_training/drought/logistic_regression/exclude_year_and_f13.py
```

Run a wildfire Logistic Regression experiment:

```powershell
.\.venv\Scripts\python.exe ml_training/wildfire/logistic_regression/temporal_threshold_035.py
```

Run a model comparison with and without drought information:

```powershell
.\.venv\Scripts\python.exe ml_training/wildfire/comparison/compare_models_with_without_drought.py
```

### Experimental limitations

The experiment scripts use different data splits, features, model configurations and decision thresholds. Their results should not be assumed to equal the thesis tables or the deployed model's 0.40 decision threshold.

Some historical experiments perform feature selection or imputation before cross-validation, select thresholds using training or test predictions, or use evaluation folds for early stopping.

These configurations are preserved for historical transparency. Independent temporal validation, fold-local preprocessing and independent threshold optimization would be necessary for stronger performance claims.

The training dataset is limited in size, and the wildfire target is imbalanced.

## Getting started

The API documentation, local metadata and sample views can be explored without database credentials. Full predictions require a populated Supabase project.

The following setup instructions use Windows PowerShell, Python 3.11, Node.js 22.12 or later, npm and Git.

Replace `REPOSITORY_URL` with the GitHub repository's clone URL.

```powershell
git clone REPOSITORY_URL drought-wildfire-risk
cd drought-wildfire-risk
```

### 1. Start the backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open the interactive API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

To check whether the API is running:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "Environmental Risk Decision Support API"
}
```

This check does not access the database or load the wildfire classifier.

### 2. Start the frontend

From the repository root, open another terminal and run:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev -- --host localhost --port 5173 --strictPort
```

Open the dashboard:

http://localhost:5173

If you change the frontend or backend ports, update `FRONTEND_ORIGIN` in `backend/.env` or `VITE_API_BASE_URL` in `frontend/.env` as appropriate.

### 3. Configure Supabase

Full predictions require a populated Supabase project.

The repository does not include database migrations or a complete seed dataset for the operational database. The small local CSV files do not populate or replace the required Supabase tables.

The private offline training workbooks are not required to start the application or use its saved inference artifact; the data-backed views still require suitable Supabase data and credentials.

| Table | Required data |
| --- | --- |
| `drought_risk_results` | `id`, `il`, `year`, `drought_risk_score` and a nonempty `risk_category` |
| `forest_fire_risk` | `il`, `year`, `month` and monthly environmental features |
| `city_coordinates` | `id`, `il_adi`, `latitude` and `longitude` |

The required environmental feature mappings are defined in [column_mapping.py](backend/app/core/column_mapping.py).

In the backend directory, copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Configure the following variables using a Supabase credential with the minimum required read access:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_key
```

Keep real credentials out of Git and browser-visible environment variables. Service-role or secret keys must remain on the server.

#### Real inference mode

Enable real wildfire inference in `backend/.env`:

```env
WILDFIRE_REAL_INFERENCE_ENABLED=true
```

The frontend example uses:

```env
VITE_WILDFIRE_MODEL_MODE=real
```

The saved wildfire inference pipeline requires scikit-learn version `1.6.1`.

Only load model artifacts from trusted sources, because deserializing untrusted Joblib files can execute code.

#### Mock inference mode

The wildfire and map views support mock inference:

```env
VITE_WILDFIRE_MODEL_MODE=mock
```

This mode still retrieves database inputs but returns a fixed mock wildfire score of 42.

The integrated risk and export pages explicitly request real inference.

## API reference

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | API health check |
| GET | `/metadata/regions` | Available regions |
| GET | `/metadata/years` | Configured year options |
| GET | `/metadata/months` | Available months |
| POST | `/location/resolve` | Resolve coordinates to a province |
| POST | `/location/resolve-address` | Resolve a province name from text |
| GET | `/predict/drought/availability` | Check drought data availability |
| GET | `/predict/forest-fire/availability` | Check wildfire data availability |
| POST | `/predict/drought/result` | Retrieve annual drought risk |
| POST | `/predict/forest-fire/next-3-months` | Generate three-month wildfire risk results |
| POST | `/predict/forest-fire/by-location` | Generate wildfire results by location |
| POST | `/predict/forest-fire/by-address` | Generate wildfire results by address |
| POST | `/predict/forest-fire/map` | Retrieve provincial monthly wildfire risk |
| POST | `/predict/combined` | Generate integrated drought and wildfire results |
| POST | `/report/generate` | Generate a structured risk report |

### Example request

The following request can be submitted to `POST /predict/combined` through Swagger UI.

```json
{
  "province": "Antalya",
  "basin": "Antalya Havzası",
  "year": 2024,
  "month": 7,
  "model_mode": "real"
}
```

The date is illustrative and requires database coverage for July through September 2024.

The response includes:

- `drought.drought_risk_score`
- `wildfire.wildfire_probability`
- `integrated.integrated_risk_score`

The available data must cover the requested three-month window. A December request may also require drought data for the following year.

## Repository structure

```text
drought-wildfire-risk-prediction/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── data/
│   │   ├── db/
│   │   ├── model_box/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── artifacts/
│   │   └── wildfire/
│   ├── docs/
│   ├── scripts/
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── lib/
│   │   └── routes/
│   ├── .env.example
│   └── package.json
│
├── ml_training/
│   ├── drought/
│   │   ├── logistic_regression/
│   │   │   ├── with_year_and_f13.py
│   │   │   ├── exclude_year_only.py
│   │   │   └── exclude_year_and_f13.py
│   │   └── catboost/
│   │       ├── exclude_year_only.py
│   │       ├── exclude_year_and_f13.py
│   │       └── expert_top15_lag_weights.py
│   │
│   ├── wildfire/
│   │   ├── preprocessing/
│   │   │   └── integrate_drought_scores.py
│   │   ├── logistic_regression/
│   │   │   ├── temporal_baseline.py
│   │   │   └── temporal_threshold_035.py
│   │   ├── catboost/
│   │   │   ├── temporal_threshold_035.py
│   │   │   ├── optuna_f1_threshold.py
│   │   │   ├── optuna_f2_threshold.py
│   │   │   └── threshold_sweep.py
│   │   └── comparison/
│   │       └── compare_models_with_without_drought.py
│   │
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

## Future improvements

- Evaluate the models on independent, temporally held-out datasets.
- Improve model calibration and decision threshold optimization.
- Expand the temporal and geographical coverage of environmental datasets.
- Document data provenance and dataset preparation procedures.
- Publish a versioned database schema and redistributable sample data.
- Replace simulated dashboard charts with traceable observations.
- Improve model interpretability and prediction-level explanations.
- Separate single-month predictions from the three-month prediction workflow.

## Intended use and limitations

This project is an academic environmental risk assessment and decision support prototype.

It is not an operational early-warning system, emergency-response service or real-time weather forecasting platform.

Some dashboard views use illustrative data. The integrated risk score is a descriptive index rather than a calibrated probability of a joint environmental event.

The results should not be used as the sole basis for real-world environmental safety decisions.

Making the repository public does not deploy the application or provide access to its Supabase database. A public deployment requires a separate security and access-control review.

## Contributors

**Beyza Aydoğmuş · Burcu Bulut · Neziha Beyazıt**

All three of us worked together on data preparation, feature engineering, model evaluation and application development. Each team member experimented with different classifiers. We compared the results together and chose the wildfire model based on the trade-off between missed fire months and false alarms.
