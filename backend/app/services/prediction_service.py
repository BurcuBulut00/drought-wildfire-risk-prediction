from app.model_box.combined_pipeline import CombinedRiskPipeline
from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    CombinedPredictionResponse,
)


class PredictionService:
    def __init__(self) -> None:
        self._pipeline = CombinedRiskPipeline()

    def predict_combined(
        self,
        request: CombinedPredictionRequest,
    ) -> CombinedPredictionResponse:
        return self._pipeline.predict(request)

