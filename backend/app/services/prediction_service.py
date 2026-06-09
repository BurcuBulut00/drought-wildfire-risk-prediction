from fastapi import HTTPException

from app.schemas.prediction_schema import (
    CombinedPredictionRequest,
    CombinedPredictionResponse,
    DroughtPredictionResult,
    LocalFeaturesUsed,
    LocalRegionData,
    ModelFeatures,
    WildfirePredictionResult,
    IntegratedPredictionResult,
)
from app.services.local_data_service import LocalDataService
from app.services.drought_result_service import (
    DroughtResultService,
    DroughtResultNotFoundError,
    DroughtResultDataAccessError,
    InvalidDroughtScoreError,
)
from app.services.wildfire_prediction_service import (
    WildfirePredictionService,
    WildfirePredictionNotFoundError,
    WildfirePredictionDataAccessError,
    WildfirePredictionFeatureError,
    WildfireRealInferenceDisabledError,
    WildfirePredictionModelError,
)


class PredictionService:
    def __init__(self) -> None:
        self._local_data = LocalDataService()
        self._drought_service = DroughtResultService()
        self._wildfire_service = WildfirePredictionService()

    def predict_combined(
        self,
        request: CombinedPredictionRequest,
    ) -> CombinedPredictionResponse:
        # Validate basic inputs
        self._validate_request(request)

        try:
            region = self._local_data.find_region(
                request.province,
                request.basin,
            )
        except RuntimeError as error:
            raise HTTPException(status_code=500, detail=str(error)) from error

        if region is None:
            raise HTTPException(
                status_code=404,
                detail=f"Local region not found for {request.province} / {request.basin}",
            )

        # Read stored drought result
        try:
            drought = self._drought_service.get_annual_drought_result(
                request.province,
                request.year,
            )
        except DroughtResultNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (DroughtResultDataAccessError, InvalidDroughtScoreError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Unexpected error loading drought result.") from exc

        # Run wildfire inference for the single selected month
        model_mode = request.model_mode or "real"
        try:
            wildfire_pred = self._wildfire_service.predict_next_3_months_mock(
                il=request.province,
                start_year=request.year,
                start_month=request.month,
                model_mode=model_mode,
            )
        except WildfireRealInferenceDisabledError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except WildfirePredictionNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except WildfirePredictionFeatureError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (WildfirePredictionDataAccessError, WildfirePredictionModelError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Unexpected error during wildfire inference.") from exc

        # Extract the monthly result matching requested year/month
        monthly_results = wildfire_pred.get("results", [])
        matching = next(
            (r for r in monthly_results if r.get("year") == request.year and r.get("month") == request.month),
            None,
        )

        if matching is None:
            raise HTTPException(
                status_code=404,
                detail=f"No wildfire prediction available for {request.province} {request.year}/{request.month}",
            )

        # Build wildfire result object
        # Try to extract common field names safely
        wildfire_probability = (
            matching.get("wildfire_probability")
            or matching.get("fire_occurrence_probability")
            or matching.get("wildfire_probability_score")
            or 0.0
        )
        wildfire_risk_score = (
            matching.get("wildfire_risk_score")
            or matching.get("wildfire_risk")
            or (wildfire_probability * 100 if isinstance(wildfire_probability, (int, float)) else 0.0)
        )

        wildfire_result = WildfirePredictionResult(
            wildfire_probability=float(wildfire_probability),
            wildfire_risk_score=float(wildfire_risk_score),
            wildfire_prediction_1_0=int(matching.get("wildfire_prediction_1_0") or matching.get("wildfire_prediction") or 0),
            risk_category=matching.get("risk_category") or matching.get("risk_category") ,
            threshold_used=(matching.get("threshold_used") if matching.get("threshold_used") is not None else None),
            feature_count=(matching.get("feature_count") if matching.get("feature_count") is not None else None),
            model_mode=model_mode,
            is_real_model_output=(model_mode == "real"),
            prediction_persisted=False,
        )

        # Build drought result object
        drought_result = DroughtPredictionResult(
            drought_risk_score=float(drought["drought_risk_score"]),
            risk_category=drought.get("risk_category"),
            kuraklik_olasilik_skoru=float(drought.get("kuraklik_olasilik_skoru")),
            model_executed=False,
            prediction_persisted=False,
            source_table=drought.get("source", "drought_risk_results"),
        )

        # Integrated synthesis (transparent rule)
        try:
            integrated_score = round((drought_result.drought_risk_score + wildfire_result.wildfire_risk_score) / 2.0, 2)
        except Exception:
            integrated_score = round(float(drought_result.drought_risk_score), 2)

        # Category bands
        if integrated_score < 25:
            integrated_category = "Düşük Entegre Risk"
        elif integrated_score < 50:
            integrated_category = "Orta Entegre Risk"
        elif integrated_score < 75:
            integrated_category = "Yüksek Entegre Risk"
        else:
            integrated_category = "Kritik Entegre Risk"

        # Dominant driver
        drought_val = float(drought_result.drought_risk_score)
        wildfire_val = float(wildfire_result.wildfire_risk_score)
        if wildfire_val - drought_val >= 15:
            dominant = "Yangın riski baskın"
        elif drought_val - wildfire_val >= 15:
            dominant = "Kuraklık riski baskın"
        else:
            dominant = "Kuraklık ve yangın birlikte etkili"

        # Interpretation
        if drought_val >= 75 and wildfire_val >= 75:
            interpretation = (
                "Kuraklık ve yangın riski birlikte yüksek; birleşik çevresel stres artmıştır."
            )
        elif wildfire_val >= 60 and drought_val >= 40:
            interpretation = (
                "Yangın riski baskın görünmektedir; kuraklık skoru yangın modeline destekleyici öncül risk katmanı olarak aktarılmıştır."
            )
        elif drought_val >= 60 and wildfire_val < 50:
            interpretation = (
                "Kuraklık stresi belirgindir ancak seçilen ay için yangın olasılığı daha sınırlıdır."
            )
        else:
            interpretation = (
                "Kuraklık ve yangın riskleri birlikte değerlendirilmiştir; yerel koşullar ve mevsimsellik göz önünde bulundurulmalıdır."
            )

        integrated_result = IntegratedPredictionResult(
            integrated_risk_score=float(integrated_score),
            integrated_risk_category=integrated_category,
            dominant_driver=dominant,
            interpretation=interpretation,
        )

        # Build final response
        response = CombinedPredictionResponse(
            input=request,
            drought=drought_result,
            wildfire=wildfire_result,
            integrated=integrated_result,
            main_factors=[],
            summary=None,
            data_source="drought_risk_results + wildfire_model",
            region=LocalRegionData(
                region_id=str(region.get("region_id")),
                province=str(region.get("province")),
                basin=str(region.get("basin")),
                geographic_region=str(region.get("geographic_region")),
                latitude=float(region.get("latitude")),
                longitude=float(region.get("longitude")),
            ),
            features_used=LocalFeaturesUsed(
                drought=self._serialize_feature_record({}),
                wildfire=self._serialize_feature_record({}),
            ),
            model_features=None,
        )

        return response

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

