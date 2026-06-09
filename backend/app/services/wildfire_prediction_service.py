from app.model_box.wildfire_model_box import (
    WildfireModelBox,
    WildfireModelFeatureError,
    WildfireModelInferenceError,
)
from app.core.config import settings
from app.services.address_location_service import (
    AddressLocationDataAccessError,
    AddressLocationNotFoundError,
    AddressLocationService,
)
from app.services.drought_result_service import (
    DroughtResultDataAccessError,
    DroughtResultNotFoundError,
    DroughtResultService,
    InvalidDroughtScoreError,
)
from app.services.forest_fire_feature_service import (
    ForestFireFeatureDataAccessError,
    ForestFireFeatureNotFoundError,
    ForestFireFeatureService,
)
from app.services.location_service import (
    LocationDataAccessError,
    LocationService,
    NoCityCoordinatesError,
)
from app.services.wildfire_feature_mapping_service import (
    WildfireFeatureMappingService,
)


class WildfirePredictionServiceError(Exception):
    pass


class WildfirePredictionNotFoundError(WildfirePredictionServiceError):
    pass


class WildfirePredictionDataAccessError(WildfirePredictionServiceError):
    pass


class WildfirePredictionFeatureError(WildfirePredictionServiceError):
    pass


class WildfireRealInferenceDisabledError(
    WildfirePredictionServiceError
):
    pass


class WildfirePredictionModelError(WildfirePredictionServiceError):
    pass


class WildfirePredictionService:
    def __init__(self) -> None:
        self._address_location_service = AddressLocationService()
        self._feature_service = ForestFireFeatureService()
        self._drought_service = DroughtResultService()
        self._location_service = LocationService()
        self._mapping_service = WildfireFeatureMappingService()
        self._model_boxes = {
            "mock": WildfireModelBox(mode="mock"),
            "real": WildfireModelBox(mode="real"),
        }

    def predict_next_3_months_by_address_mock(
        self,
        address: str,
        start_year: int,
        start_month: int,
        model_mode: str = "mock",
    ) -> dict:
        self.validate_model_mode(model_mode)
        try:
            location = self._address_location_service.resolve_address_to_city(
                address
            )
        except AddressLocationNotFoundError as exc:
            raise WildfirePredictionNotFoundError(str(exc)) from exc
        except AddressLocationDataAccessError as exc:
            raise WildfirePredictionDataAccessError(
                "Could not resolve address from Supabase."
            ) from exc
        except ValueError as exc:
            raise WildfirePredictionFeatureError(str(exc)) from exc
        except Exception as exc:
            raise WildfirePredictionServiceError(
                "Unexpected internal error while resolving address."
            ) from exc

        try:
            resolved_il = str(location["resolved_il"])
        except (KeyError, TypeError, ValueError) as exc:
            raise WildfirePredictionFeatureError(
                "Resolved address data is incomplete or invalid."
            ) from exc

        prediction = self.predict_next_3_months_mock(
            il=resolved_il,
            start_year=start_year,
            start_month=start_month,
            model_mode=model_mode,
        )
        return {
            "resolved_location": location,
            "prediction": prediction,
        }

    def predict_next_3_months_by_location_mock(
        self,
        latitude: float,
        longitude: float,
        start_year: int,
        start_month: int,
        model_mode: str = "mock",
    ) -> dict:
        self.validate_model_mode(model_mode)
        try:
            location = self._location_service.resolve_nearest_city(
                latitude,
                longitude,
            )
        except NoCityCoordinatesError as exc:
            raise WildfirePredictionNotFoundError(str(exc)) from exc
        except LocationDataAccessError as exc:
            raise WildfirePredictionDataAccessError(
                "Could not resolve location from Supabase."
            ) from exc
        except ValueError as exc:
            raise WildfirePredictionFeatureError(str(exc)) from exc
        except Exception as exc:
            raise WildfirePredictionServiceError(
                "Unexpected internal error while resolving location."
            ) from exc

        try:
            resolved_il = str(location["il_adi"])
            resolved_location = {
                "resolved_il": resolved_il,
                "latitude": float(location["latitude"]),
                "longitude": float(location["longitude"]),
                "distance_km": float(location["distance_km"]),
                "source": "city_coordinates",
            }
        except (KeyError, TypeError, ValueError) as exc:
            raise WildfirePredictionFeatureError(
                "Resolved location data is incomplete or invalid."
            ) from exc

        prediction = self.predict_next_3_months_mock(
            il=resolved_il,
            start_year=start_year,
            start_month=start_month,
            model_mode=model_mode,
        )
        return {
            "resolved_location": resolved_location,
            "prediction": prediction,
        }

    def predict_next_3_months_mock(
        self,
        il: str,
        start_year: int,
        start_month: int,
        model_mode: str = "mock",
    ) -> dict:
        self._validate_inputs(il, start_year, start_month)
        self.validate_model_mode(model_mode)
        target_months = self._calculate_target_months(
            start_year,
            start_month,
        )
        drought_results_by_year: dict[int, dict] = {}
        monthly_results = []

        for target_year, target_month in target_months:
            monthly_results.append(
                self._prepare_monthly_prediction(
                    il,
                    target_year,
                    target_month,
                    drought_results_by_year,
                    model_mode,
                )
            )

        return {
            "il": il.strip(),
            "start_year": start_year,
            "start_month": start_month,
            "target_months": [
                {"year": year, "month": month}
                for year, month in target_months
            ],
            "results": monthly_results,
            "model_mode": model_mode,
            "is_real_model_output": model_mode == "real",
            "prediction_persisted": False,
            "warning": (
                "Real wildfire model output. Prediction is not persisted."
                if model_mode == "real"
                else (
                    "Mock output only. Real wildfire model is not "
                    "connected yet."
                )
            ),
        }

    def _prepare_monthly_prediction(
        self,
        il: str,
        year: int,
        month: int,
        drought_results_by_year: dict[int, dict],
        model_mode: str = "mock",
    ) -> dict:
        sample_name = f"{il.strip()} / {year} / {month}"

        try:
            raw_row = self._feature_service.get_feature_row(il, year, month)
            drought = drought_results_by_year.get(year)
            if drought is None:
                drought = self._drought_service.get_annual_drought_result(
                    il,
                    year,
                )
                drought_results_by_year[year] = drought

            mapped_features = (
                self._mapping_service.map_db_row_to_model_features(raw_row)
            )
            external_features = {
                "Kuraklik_Olasilik_Skoru": drought[
                    "kuraklik_olasilik_skoru"
                ],
            }
            features = self._mapping_service.merge_external_features(
                mapped_features,
                external_features,
            )
            prediction = self._model_boxes[model_mode].predict(features)

            drought_category = drought.get("risk_category")
            if not isinstance(drought_category, str) or not drought_category:
                raise WildfirePredictionFeatureError(
                    f"Could not prepare wildfire prediction for "
                    f"{sample_name}: drought risk category is missing."
                )

            return {
                "il": str(raw_row.get("il", il.strip())),
                "year": year,
                "month": month,
                "drought_risk_score": drought["drought_risk_score"],
                "drought_risk_category": drought_category,
                "kuraklik_olasilik_skoru": drought[
                    "kuraklik_olasilik_skoru"
                ],
                "kuraklik_sentetik_mi": 0,
                "duplicate_count": raw_row.get("duplicate_count"),
                "duplicate_resolution": raw_row.get(
                    "duplicate_resolution"
                ),
                **prediction,
            }
        except (
            ForestFireFeatureNotFoundError,
            DroughtResultNotFoundError,
        ) as exc:
            raise WildfirePredictionNotFoundError(
                f"Could not prepare wildfire prediction for "
                f"{sample_name}: {exc}"
            ) from exc
        except (
            ForestFireFeatureDataAccessError,
            DroughtResultDataAccessError,
        ) as exc:
            raise WildfirePredictionDataAccessError(
                f"Could not prepare wildfire prediction for "
                f"{sample_name}: source data could not be loaded."
            ) from exc
        except (
            InvalidDroughtScoreError,
            WildfireModelFeatureError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise WildfirePredictionFeatureError(
                f"Could not prepare wildfire prediction for "
                f"{sample_name}: {exc}"
            ) from exc
        except WildfireModelInferenceError as exc:
            raise WildfirePredictionModelError(
                f"Could not run real wildfire model for "
                f"{sample_name}: {exc}"
            ) from exc
        except Exception as exc:
            raise WildfirePredictionServiceError(
                f"Could not prepare wildfire prediction for "
                f"{sample_name}: unexpected internal error."
            ) from exc

    def _prepare_monthly_mock_prediction(
        self,
        il: str,
        year: int,
        month: int,
        drought_results_by_year: dict[int, dict],
    ) -> dict:
        return self._prepare_monthly_prediction(
            il,
            year,
            month,
            drought_results_by_year,
            "mock",
        )

    def validate_model_mode(self, model_mode: str) -> None:
        if model_mode not in self._model_boxes:
            raise WildfirePredictionFeatureError(
                "model_mode must be either 'mock' or 'real'."
            )
        if (
            model_mode == "real"
            and not settings.wildfire_real_inference_enabled
        ):
            raise WildfireRealInferenceDisabledError(
                "Real wildfire model inference is disabled in backend "
                "configuration. Enable "
                "WILDFIRE_REAL_INFERENCE_ENABLED=true to use "
                "model_mode='real'."
            )

    def _calculate_target_months(
        self,
        start_year: int,
        start_month: int,
    ) -> list[tuple[int, int]]:
        target_months = []
        for offset in range(3):
            month_index = start_month - 1 + offset
            year = start_year + month_index // 12
            month = month_index % 12 + 1
            target_months.append((year, month))
        return target_months

    def _validate_inputs(
        self,
        il: str,
        start_year: int,
        start_month: int,
    ) -> None:
        if not isinstance(il, str) or not il.strip():
            raise WildfirePredictionFeatureError(
                "il must be a non-empty string."
            )
        if (
            isinstance(start_year, bool)
            or not isinstance(start_year, int)
            or not 2000 <= start_year <= 2100
        ):
            raise WildfirePredictionFeatureError(
                "start_year must be an integer between 2000 and 2100."
            )
        if (
            isinstance(start_month, bool)
            or not isinstance(start_month, int)
            or not 1 <= start_month <= 12
        ):
            raise WildfirePredictionFeatureError(
                "start_month must be an integer between 1 and 12."
            )
