from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    province: str = Field(..., examples=["Muğla"])
    basin: str = Field(..., examples=["Büyük Menderes"])
    year: int = Field(..., examples=[2024])
    month: int = Field(..., ge=1, le=12, examples=[7])


class ReportGenerateResponse(BaseModel):
    input: ReportGenerateRequest
    report_title: str
    risk_overview: str
    key_findings: list[str]
    recommendations: list[str]
    note: str

