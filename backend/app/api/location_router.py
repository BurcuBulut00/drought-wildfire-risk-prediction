from fastapi import APIRouter, HTTPException, status

from app.schemas.location_schema import (
    AddressResolveRequest,
    AddressResolveResponse,
    LocationResolveRequest,
    LocationResolveResponse,
)
from app.services.address_location_service import (
    AddressLocationDataAccessError,
    AddressLocationNotFoundError,
    AddressLocationService,
)
from app.services.location_service import (
    LocationDataAccessError,
    LocationService,
    NoCityCoordinatesError,
)


router = APIRouter(prefix="/location", tags=["Location"])
location_service = LocationService()
address_location_service = AddressLocationService()


@router.post("/resolve", response_model=LocationResolveResponse)
def resolve_location(
    request: LocationResolveRequest,
) -> LocationResolveResponse:
    try:
        result = location_service.resolve_nearest_city(
            request.latitude,
            request.longitude,
        )
    except NoCityCoordinatesError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except LocationDataAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return LocationResolveResponse(**result)


@router.post(
    "/resolve-address",
    response_model=AddressResolveResponse,
)
def resolve_address(
    request: AddressResolveRequest,
) -> AddressResolveResponse:
    try:
        result = address_location_service.resolve_address_to_city(
            request.address
        )
    except AddressLocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except AddressLocationDataAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected internal error while resolving address.",
        ) from exc

    return AddressResolveResponse(**result)
