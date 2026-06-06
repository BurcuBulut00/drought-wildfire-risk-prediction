from app.model_box.base_model_box import BaseModelBox
from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    WildfirePredictionResult,
)


class WildfireModelBox(BaseModelBox):
    def __init__(self) -> None:
        super().__init__()
        # TODO: Connect the trained wildfire risk model artifacts here later.

    def predict(self, input_data: CombinedPredictionRequest) -> WildfirePredictionResult:
        # TODO: Replace this mock response with wildfire preprocessing and inference.
        _ = input_data
        return WildfirePredictionResult(
            fire_occurrence_probability=0.81,
            large_fire_probability=0.46,
            burned_area_regime="High",
            risk_level="Very High",
        )

