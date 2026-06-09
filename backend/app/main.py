from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.drought_result_router import router as drought_result_router
from app.api.forest_fire_prediction_router import (
    router as forest_fire_prediction_router,
)
from app.api.health_router import router as health_router
from app.api.location_router import router as location_router
from app.api.metadata_router import router as metadata_router
from app.api.prediction_router import router as prediction_router
from app.api.report_router import router as report_router
from app.core.config import settings


app = FastAPI(
    title="Environmental Risk Decision Support API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(location_router)
app.include_router(drought_result_router)
app.include_router(forest_fire_prediction_router)
app.include_router(metadata_router)
app.include_router(prediction_router)
app.include_router(report_router)


@app.get("/")
def get_root() -> dict[str, str]:
    return {
        "message": "Environmental Risk Decision Support API is running",
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
        "version": "0.1.0",
    }
