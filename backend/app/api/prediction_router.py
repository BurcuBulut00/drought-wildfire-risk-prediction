from fastapi import APIRouter

from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    CombinedPredictionResponse,
)
from app.services.prediction_service import PredictionService


router = APIRouter(prefix="/predict", tags=["Prediction"])
prediction_service = PredictionService()


@router.post("/combined", response_model=CombinedPredictionResponse)
def predict_combined(
    request: CombinedPredictionRequest,
) -> CombinedPredictionResponse:
    return prediction_service.predict_combined(request)

