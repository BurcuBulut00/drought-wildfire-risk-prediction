from app.model_box.base_model_box import BaseModelBox
from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    DroughtPredictionResult,
)


class DroughtModelBox(BaseModelBox):
    def __init__(self) -> None:
        super().__init__()
        # TODO: Connect the trained drought risk model artifact here later.

    def predict(self, input_data: CombinedPredictionRequest) -> DroughtPredictionResult:
        # TODO: Replace this mock response with drought model preprocessing and inference.
        _ = input_data
        return DroughtPredictionResult(
            risk_score=0.72,
            risk_label="High",
            target="F12_Critical_Fill_Risk_1_0",
        )

