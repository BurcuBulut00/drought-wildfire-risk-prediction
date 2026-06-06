from fastapi import APIRouter

from app.schemas.metadata_schema import MonthItem, RegionItem
from app.services.metadata_service import MetadataService


router = APIRouter(prefix="/metadata", tags=["Metadata"])
metadata_service = MetadataService()


@router.get("/regions", response_model=dict[str, list[RegionItem]])
def get_regions() -> dict[str, list[RegionItem]]:
    return {"regions": metadata_service.get_regions()}


@router.get("/years")
def get_years() -> dict[str, list[int]]:
    return {"years": metadata_service.get_years()}


@router.get("/months", response_model=dict[str, list[MonthItem]])
def get_months() -> dict[str, list[MonthItem]]:
    return {"months": metadata_service.get_months()}

