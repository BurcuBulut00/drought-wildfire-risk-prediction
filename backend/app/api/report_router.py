from fastapi import APIRouter

from app.schemas.report_schema import ReportGenerateRequest, ReportGenerateResponse
from app.services.report_service import ReportService


router = APIRouter(prefix="/report", tags=["Report"])
report_service = ReportService()


@router.post("/generate", response_model=ReportGenerateResponse)
def generate_report(request: ReportGenerateRequest) -> ReportGenerateResponse:
    return report_service.generate_report(request)

