# Environmental Risk Decision Support API

FastAPI backend skeleton for an environmental risk decision-support graduation thesis project.

The backend is prepared to later wrap two trained blackbox machine learning models:

- Drought risk model
- Wildfire risk model

Phase 1 contains only mock/static responses and placeholder model box classes. The backend does not train models.

## Create A Virtual Environment

```bash
cd backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run The Backend

```bash
uvicorn app.main:app --reload
```

The API will be available at:

```text
http://localhost:8000
```

Swagger documentation will be available at:

```text
http://localhost:8000/docs
```

## Available Endpoints

- `GET /health`
- `GET /metadata/regions`
- `GET /metadata/years`
- `GET /metadata/months`
- `POST /predict/combined`
- `POST /report/generate`

## Phase 1 Scope

The following are intentionally not included in this phase:

- Database
- Real model artifact loading
- Deployment
- Authentication
- Supabase
- SQLite
- Docker
- Frontend integration

