from app.services.wildfire_availability_service import (
    WildfireAvailabilityDataAccessError,
    WildfireAvailabilityNotFoundError,
    WildfireAvailabilityService,
)
from app.services.wildfire_prediction_service import (
    WildfirePredictionDataAccessError,
    WildfirePredictionFeatureError,
    WildfirePredictionModelError,
    WildfirePredictionNotFoundError,
    WildfireRealInferenceDisabledError,
    WildfirePredictionService,
    WildfirePredictionServiceError,
)


class WildfireMapServiceError(Exception):
    pass


class WildfireMapNotFoundError(WildfireMapServiceError):
    pass


class WildfireMapDataAccessError(WildfireMapServiceError):
    pass


class WildfireMapFeatureError(WildfireMapServiceError):
    pass


class WildfireMapRealInferenceDisabledError(WildfireMapServiceError):
    pass


class WildfireMapModelError(WildfireMapServiceError):
    pass


class WildfireMapService:
    def __init__(self) -> None:
        self._availability_service = WildfireAvailabilityService()
        self._prediction_service = WildfirePredictionService()

    def get_map_points_mock(
        self,
        year: int,
        month: int,
        include_unavailable: bool = False,
        model_mode: str = "mock",
    ) -> dict:
        self._validate_inputs(year, month, include_unavailable)
        try:
            self._prediction_service.validate_model_mode(model_mode)
        except WildfireRealInferenceDisabledError as exc:
            raise WildfireMapRealInferenceDisabledError(str(exc)) from exc
        except WildfirePredictionFeatureError as exc:
            raise WildfireMapFeatureError(str(exc)) from exc

        try:
            availability = self._availability_service.get_availability(year)
        except WildfireAvailabilityNotFoundError as exc:
            raise WildfireMapNotFoundError(str(exc)) from exc
        except WildfireAvailabilityDataAccessError as exc:
            raise WildfireMapDataAccessError(str(exc)) from exc

        cities = [
            city
            for city in availability["cities"]
            if month in city["available_months"]
        ]
        if not cities:
            raise WildfireMapNotFoundError(
                f"No wildfire map data found for {year} / {month}."
            )

        points = []
        skipped_items = []
        failure_types: set[str] = set()

        for city in cities:
            city_name = city["il"]
            if not city["has_coordinates"]:
                skipped_items.append(
                    {
                        "il": city_name,
                        "reason": "Coordinates are not available.",
                    }
                )
                failure_types.add("not_found")
                continue

            try:
                monthly_prediction = (
                    self._prediction_service
                    ._prepare_monthly_prediction(
                        city_name,
                        year,
                        month,
                        {},
                        model_mode,
                    )
                )
            except WildfirePredictionNotFoundError as exc:
                skipped_items.append(
                    {"il": city_name, "reason": str(exc)}
                )
                failure_types.add("not_found")
                continue
            except WildfirePredictionFeatureError as exc:
                skipped_items.append(
                    {"il": city_name, "reason": str(exc)}
                )
                failure_types.add("feature")
                continue
            except WildfirePredictionDataAccessError as exc:
                skipped_items.append(
                    {"il": city_name, "reason": str(exc)}
                )
                failure_types.add("data_access")
                continue
            except WildfirePredictionModelError as exc:
                skipped_items.append(
                    {"il": city_name, "reason": str(exc)}
                )
                failure_types.add("model")
                continue
            except WildfirePredictionServiceError as exc:
                skipped_items.append(
                    {"il": city_name, "reason": str(exc)}
                )
                failure_types.add("internal")
                continue

            point = {
                "il": monthly_prediction["il"],
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "year": monthly_prediction["year"],
                "month": monthly_prediction["month"],
                "drought_risk_score": monthly_prediction[
                    "drought_risk_score"
                ],
                "drought_risk_category": monthly_prediction[
                    "drought_risk_category"
                ],
                "kuraklik_olasilik_skoru": monthly_prediction[
                    "kuraklik_olasilik_skoru"
                ],
                "kuraklik_sentetik_mi": monthly_prediction[
                    "kuraklik_sentetik_mi"
                ],
                "feature_count": monthly_prediction["feature_count"],
                "duplicate_count": monthly_prediction.get(
                    "duplicate_count"
                ),
                "duplicate_resolution": monthly_prediction.get(
                    "duplicate_resolution"
                ),
                "model_ready": monthly_prediction["model_ready"],
                "model_mode": monthly_prediction["model_mode"],
                "is_real_model_output": monthly_prediction[
                    "is_real_model_output"
                ],
                "prediction_persisted": monthly_prediction[
                    "prediction_persisted"
                ],
            }
            output_fields = (
                (
                    "mock_wildfire_risk_score",
                    "mock_risk_category",
                )
                if model_mode == "mock"
                else (
                    "model_name",
                    "model_target",
                    "threshold_used",
                    "wildfire_probability",
                    "wildfire_prediction_1_0",
                    "wildfire_risk_score",
                    "risk_category",
                )
            )
            point.update(
                {
                    field: monthly_prediction[field]
                    for field in output_fields
                }
            )
            points.append(point)

        if not points:
            self._raise_all_failed(year, month, failure_types)

        return {
            "year": year,
            "month": month,
            "point_count": len(points),
            "skipped_count": len(skipped_items),
            "points": points,
            "skipped": skipped_items if include_unavailable else [],
            "model_mode": model_mode,
            "is_real_model_output": model_mode == "real",
            "prediction_persisted": False,
            "warning": (
                "Real wildfire model output. Predictions are not persisted."
                if model_mode == "real"
                else (
                    "Map predictions are mock-only. Real wildfire model is "
                    "not connected yet."
                )
            ),
        }

    def _raise_all_failed(
        self,
        year: int,
        month: int,
        failure_types: set[str],
    ) -> None:
        message = (
            f"No wildfire map points could be prepared for {year} / {month}."
        )
        if "data_access" in failure_types:
            raise WildfireMapDataAccessError(message)
        if "model" in failure_types:
            raise WildfireMapModelError(message)
        if "feature" in failure_types:
            raise WildfireMapFeatureError(message)
        if "internal" in failure_types:
            raise WildfireMapServiceError(message)
        raise WildfireMapNotFoundError(message)

    def _validate_inputs(
        self,
        year: int,
        month: int,
        include_unavailable: bool,
    ) -> None:
        if (
            isinstance(year, bool)
            or not isinstance(year, int)
            or not 2000 <= year <= 2100
        ):
            raise WildfireMapFeatureError(
                "year must be an integer between 2000 and 2100."
            )
        if (
            isinstance(month, bool)
            or not isinstance(month, int)
            or not 1 <= month <= 12
        ):
            raise WildfireMapFeatureError(
                "month must be an integer between 1 and 12."
            )
        if not isinstance(include_unavailable, bool):
            raise WildfireMapFeatureError(
                "include_unavailable must be a boolean."
            )
