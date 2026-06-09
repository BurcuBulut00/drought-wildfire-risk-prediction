from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.forest_fire_prediction_schema import (
    ForestFireAvailabilityResponse,
    ForestFireByAddressRequest,
    ForestFireByAddressResponse,
    ForestFireByLocationRequest,
    ForestFireByLocationResponse,
    ForestFireMapRequest,
    ForestFireMapResponse,
    ForestFireNext3MonthsRequest,
    ForestFireNext3MonthsResponse,
)
from app.services.wildfire_availability_service import (
    WildfireAvailabilityDataAccessError,
    WildfireAvailabilityNotFoundError,
    WildfireAvailabilityService,
    WildfireAvailabilityServiceError,
)
from app.services.wildfire_map_service import (
    WildfireMapDataAccessError,
    WildfireMapFeatureError,
    WildfireMapModelError,
    WildfireMapNotFoundError,
    WildfireMapRealInferenceDisabledError,
    WildfireMapService,
    WildfireMapServiceError,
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


router = APIRouter(prefix="/predict/forest-fire", tags=["Forest Fire"])
wildfire_prediction_service = WildfirePredictionService()
wildfire_availability_service = WildfireAvailabilityService()
wildfire_map_service = WildfireMapService()


def _raise_prediction_http_error(exc: Exception) -> None:
    if isinstance(exc, WildfireRealInferenceDisabledError):
        status_code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, WildfirePredictionNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, WildfirePredictionFeatureError):
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif isinstance(
        exc,
        (WildfirePredictionDataAccessError, WildfirePredictionModelError),
    ):
        status_code = status.HTTP_502_BAD_GATEWAY
    else:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    raise HTTPException(
        status_code=status_code,
        detail=str(exc),
    ) from exc


def _raise_availability_http_error(exc: Exception) -> None:
    if isinstance(exc, WildfireAvailabilityNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, WildfireAvailabilityDataAccessError):
        status_code = status.HTTP_502_BAD_GATEWAY
    elif isinstance(exc, ValueError):
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    else:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    raise HTTPException(status_code=status_code, detail=str(exc)) from exc


def _raise_map_http_error(exc: Exception) -> None:
    if isinstance(exc, WildfireMapRealInferenceDisabledError):
        status_code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, WildfireMapNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, WildfireMapFeatureError):
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif isinstance(
        exc,
        (WildfireMapDataAccessError, WildfireMapModelError),
    ):
        status_code = status.HTTP_502_BAD_GATEWAY
    else:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@router.get(
    "/availability",
    response_model=ForestFireAvailabilityResponse,
)
def get_forest_fire_availability(
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
) -> ForestFireAvailabilityResponse:
    try:
        result = wildfire_availability_service.get_availability(year)
    except (WildfireAvailabilityServiceError, ValueError) as exc:
        _raise_availability_http_error(exc)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while loading availability.",
        ) from exc

    return ForestFireAvailabilityResponse(**result)


@router.post(
    "/map",
    response_model=ForestFireMapResponse,
)
def get_forest_fire_map_points_mock(
    request: ForestFireMapRequest,
) -> ForestFireMapResponse:
    try:
        result = wildfire_map_service.get_map_points_mock(
            request.year,
            request.month,
            request.include_unavailable,
            request.model_mode,
        )
    except WildfireMapServiceError as exc:
        _raise_map_http_error(exc)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while preparing map points.",
        ) from exc

    return ForestFireMapResponse(**result)


@router.post(
    "/by-address",
    response_model=ForestFireByAddressResponse,
)
def predict_next_3_months_by_address_mock(
    request: ForestFireByAddressRequest,
) -> ForestFireByAddressResponse:
    try:
        result = (
            wildfire_prediction_service.predict_next_3_months_by_address_mock(
                request.address,
                request.start_year,
                request.start_month,
                request.model_mode,
            )
        )
    except WildfirePredictionServiceError as exc:
        _raise_prediction_http_error(exc)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while preparing prediction.",
        ) from exc

    return ForestFireByAddressResponse(**result)


@router.post(
    "/next-3-months",
    response_model=ForestFireNext3MonthsResponse,
)
def predict_next_3_months_mock(
    request: ForestFireNext3MonthsRequest,
) -> ForestFireNext3MonthsResponse:
    try:
        result = (
            wildfire_prediction_service.predict_next_3_months_mock(
                request.il,
                request.start_year,
                request.start_month,
                request.model_mode,
            )
        )
    except WildfirePredictionServiceError as exc:
        _raise_prediction_http_error(exc)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while preparing prediction.",
        ) from exc

    return ForestFireNext3MonthsResponse(**result)


@router.post(
    "/by-location",
    response_model=ForestFireByLocationResponse,
)
def predict_next_3_months_by_location_mock(
    request: ForestFireByLocationRequest,
) -> ForestFireByLocationResponse:
    try:
        result = (
            wildfire_prediction_service.predict_next_3_months_by_location_mock(
                request.latitude,
                request.longitude,
                request.start_year,
                request.start_month,
                request.model_mode,
            )
        )
    except WildfirePredictionServiceError as exc:
        _raise_prediction_http_error(exc)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while preparing prediction.",
        ) from exc

    return ForestFireByLocationResponse(**result)
