from app.model_box.drought_box import DroughtModelBox
from app.model_box.wildfire_box import WildfireModelBox
from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    CombinedPredictionResponse,
)


class CombinedRiskPipeline:
    def __init__(self) -> None:
        self.drought_model = DroughtModelBox()
        self.wildfire_model = WildfireModelBox()

    def predict(self, request: CombinedPredictionRequest) -> CombinedPredictionResponse:
        # TODO: Add shared feature preparation and model orchestration after artifacts exist.
        drought_result = self.drought_model.predict(request)
        wildfire_result = self.wildfire_model.predict(request)

        return CombinedPredictionResponse(
            input=request,
            drought=drought_result,
            wildfire=wildfire_result,
            main_factors=[
                "High drought risk score",
                "High temperature anomaly",
                "Low relative humidity",
                "Low precipitation",
            ],
            summary=(
                "Selected region shows elevated wildfire risk due to accumulated "
                "drought stress and unfavorable meteorological conditions."
            ),
        )

