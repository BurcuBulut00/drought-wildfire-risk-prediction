from fastapi import HTTPException

from app.model_box.combined_pipeline import CombinedRiskPipeline
from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    CombinedPredictionResponse,
    DroughtPredictionResult,
    LocalFeaturesUsed,
    LocalRegionData,
    ModelFeatures,
    WildfirePredictionResult,
)
from app.services.local_data_service import LocalDataService


MOCK_RISK_SCORE_BY_LABEL = {
    "Low": 0.25,
    "Medium": 0.55,
    "High": 0.78,
    "Very High": 0.92,
}

DROUGHT_MODEL_FEATURE_FIELDS = (
    "year",
    "month",
    "temperature_avg_c",
    "precipitation_mm",
    "humidity_percent",
    "soil_moisture_index",
    "ndvi",
    "spi",
)

WILDFIRE_MODEL_FEATURE_FIELDS = (
    "year",
    "month",
    "temperature_avg_c",
    "humidity_percent",
    "wind_speed_kmh",
    "precipitation_mm",
    "vegetation_index",
    "drought_score",
)


class PredictionService:
    def __init__(self) -> None:
        self._pipeline = CombinedRiskPipeline()
        self._local_data = LocalDataService()

    def predict_combined(
        self,
        request: CombinedPredictionRequest,
    ) -> CombinedPredictionResponse:
        self._validate_request(request)

        try:
            region = self._local_data.find_region(
                request.province,
                request.basin,
            )
            drought_record = self._local_data.find_drought_record(
                request.province,
                request.basin,
                request.year,
                request.month,
            )
            wildfire_record = self._local_data.find_wildfire_record(
                request.province,
                request.basin,
                request.year,
                request.month,
            )
        except RuntimeError as error:
            raise HTTPException(status_code=500, detail=str(error)) from error

        key_description = (
            f"{request.province} / {request.basin} / "
            f"{request.year} / {request.month}"
        )

        if region is None:
            raise HTTPException(
                status_code=404,
                detail=f"Local region not found for {request.province} / {request.basin}",
            )
        if drought_record is None:
            raise HTTPException(
                status_code=404,
                detail=f"Local drought feature record not found for {key_description}",
            )
        if wildfire_record is None:
            raise HTTPException(
                status_code=404,
                detail=f"Local wildfire feature record not found for {key_description}",
            )

        prediction = self._pipeline.predict(request)
        model_features = self._build_model_features(
            region,
            drought_record,
            wildfire_record,
        )
        drought_result, wildfire_result = self._build_demo_results(
            prediction,
            drought_record,
            wildfire_record,
        )

        return self._build_response(
            prediction,
            region,
            drought_record,
            wildfire_record,
            model_features,
            drought_result,
            wildfire_result,
        )

    @staticmethod
    def _build_model_features(
        region: dict[str, object],
        drought_record: dict[str, str],
        wildfire_record: dict[str, str],
    ) -> ModelFeatures:
        shared_location_features = {
            "latitude": float(region["latitude"]),
            "longitude": float(region["longitude"]),
        }

        return ModelFeatures(
            drought={
                **shared_location_features,
                **PredictionService._select_numeric_features(
                    drought_record,
                    DROUGHT_MODEL_FEATURE_FIELDS,
                ),
            },
            wildfire={
                **shared_location_features,
                **PredictionService._select_numeric_features(
                    wildfire_record,
                    WILDFIRE_MODEL_FEATURE_FIELDS,
                ),
            },
        )

    @staticmethod
    def _build_demo_results(
        prediction: CombinedPredictionResponse,
        drought_record: dict[str, str],
        wildfire_record: dict[str, str],
    ) -> tuple[DroughtPredictionResult, WildfirePredictionResult]:
        drought_label = drought_record["drought_risk_label"]
        wildfire_label = wildfire_record["wildfire_risk_label"]

        drought_result = prediction.drought.model_copy(
            update={
                "risk_label": drought_label,
                "risk_score": MOCK_RISK_SCORE_BY_LABEL.get(
                    drought_label,
                    prediction.drought.risk_score,
                ),
            }
        )
        wildfire_result = prediction.wildfire.model_copy(
            update={
                "risk_level": wildfire_label,
                "fire_occurrence_probability": MOCK_RISK_SCORE_BY_LABEL.get(
                    wildfire_label,
                    prediction.wildfire.fire_occurrence_probability,
                ),
            }
        )

        return drought_result, wildfire_result

    @staticmethod
    def _build_response(
        prediction: CombinedPredictionResponse,
        region: dict[str, object],
        drought_record: dict[str, str],
        wildfire_record: dict[str, str],
        model_features: ModelFeatures,
        drought_result: DroughtPredictionResult,
        wildfire_result: WildfirePredictionResult,
    ) -> CombinedPredictionResponse:
        return prediction.model_copy(
            update={
                "drought": drought_result,
                "wildfire": wildfire_result,
                "data_source": "local_files",
                "region": LocalRegionData(
                    region_id=str(region["region_id"]),
                    province=str(region["province"]),
                    basin=str(region["basin"]),
                    geographic_region=str(region["geographic_region"]),
                    latitude=float(region["latitude"]),
                    longitude=float(region["longitude"]),
                ),
                "features_used": LocalFeaturesUsed(
                    drought=PredictionService._serialize_feature_record(
                        drought_record
                    ),
                    wildfire=PredictionService._serialize_feature_record(
                        wildfire_record
                    ),
                ),
                "model_features": model_features,
            }
        )

    @staticmethod
    def _validate_request(request: CombinedPredictionRequest) -> None:
        if request.year <= 0:
            raise HTTPException(
                status_code=400,
                detail="Year must be a positive integer.",
            )
        if request.month < 1 or request.month > 12:
            raise HTTPException(
                status_code=400,
                detail="Month must be between 1 and 12.",
            )

    @staticmethod
    def _serialize_feature_record(
        record: dict[str, str],
    ) -> dict[str, str | int | float]:
        return {
            key: PredictionService._convert_feature_value(value)
            for key, value in record.items()
        }

    @staticmethod
    def _select_numeric_features(
        record: dict[str, str],
        feature_fields: tuple[str, ...],
    ) -> dict[str, int | float]:
        features: dict[str, int | float] = {}

        for field in feature_fields:
            value = PredictionService._convert_feature_value(record[field])
            if not isinstance(value, (int, float)):
                raise HTTPException(
                    status_code=500,
                    detail=f"Local model feature is not numeric: {field}",
                )
            features[field] = value

        return features

    @staticmethod
    def _convert_feature_value(value: str) -> str | int | float:
        stripped_value = value.strip()

        try:
            return int(stripped_value)
        except ValueError:
            pass

        try:
            return float(stripped_value)
        except ValueError:
            return value

