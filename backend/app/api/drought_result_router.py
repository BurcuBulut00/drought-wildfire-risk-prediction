from fastapi import APIRouter, HTTPException

from app.schemas.drought_result_schema import (
    DroughtResultRequest,
    DroughtResultResponse,
    DroughtAvailabilityResponse,
)
from app.services.drought_result_service import (
    DroughtResultService,
    DroughtResultDataAccessError,
    DroughtResultNotFoundError,
    InvalidDroughtScoreError,
)

router = APIRouter(prefix="/predict/drought", tags=["Drought Result"])
drought_service = DroughtResultService()


@router.post("/result", response_model=DroughtResultResponse)
def get_drought_result(request: DroughtResultRequest) -> DroughtResultResponse:
    """
    Get stored drought result for a province and year.

    Reads pre-computed drought risk results from the drought_risk_results table
    in Supabase. No model inference is performed on-demand.

    **Response indicators:**
    - `model_executed=False`: Results are pre-computed, not generated here
    - `prediction_persisted=False`: No new data is stored
    """
    try:
        result = drought_service.get_annual_drought_result(request.il, request.year)
    except DroughtResultNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except (DroughtResultDataAccessError, InvalidDroughtScoreError) as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unexpected error while retrieving drought result.",
        ) from exc

    return DroughtResultResponse(
        il=result["il"],
        year=result["year"],
        drought_risk_score=result["drought_risk_score"],
        risk_category=result.get("risk_category"),
        kuraklik_olasilik_skoru=result["kuraklik_olasilik_skoru"],
        source_table=result.get("source", "drought_risk_results"),
        model_executed=False,
        prediction_persisted=False,
    )


@router.get("/availability", response_model=DroughtAvailabilityResponse)
def get_drought_availability() -> DroughtAvailabilityResponse:
    """
    Get available years and provinces from the stored drought_risk_results table.

    Useful for populating dropdowns and validating user input.
    """
    try:
        from app.db.supabase_client import get_supabase_client

        client = get_supabase_client()
        response = (
            client.table("drought_risk_results")
            .select("il,year")
            .execute()
        )

        if not response.data:
            return DroughtAvailabilityResponse(
                available_years=[],
                available_cities=[],
                total_results=0,
            )

        years_set = set()
        cities_set = set()

        for row in response.data:
            if isinstance(row.get("year"), int):
                years_set.add(row["year"])
            if isinstance(row.get("il"), str):
                cities_set.add(row["il"])

        return DroughtAvailabilityResponse(
            available_years=sorted(list(years_set)),
            available_cities=sorted(list(cities_set)),
            total_results=len(response.data),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve drought availability.",
        ) from exc
