from datetime import datetime
from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    province: str = Field(..., examples=["Antalya"], description="Province/İl name")
    basin: str = Field(default="", examples=["Antalya Havzası"], description="Basin name (optional)")
    year: int = Field(..., examples=[2026], ge=2000, le=2100)
    month: int = Field(..., ge=1, le=12, examples=[6])
    model_mode: str = Field(default="real", examples=["real", "mock"], description="Model mode: real or mock")
    report_format: str = Field(default="decision_support", examples=["decision_support"])


class DroughtResultSchema(BaseModel):
    drought_risk_score: float
    risk_category: str
    kuraklik_olasilik_skoru: float
    model_executed: bool
    prediction_persisted: bool
    source_table: str


class WildfireResultSchema(BaseModel):
    wildfire_probability: float
    wildfire_risk_score: float
    wildfire_prediction_1_0: int
    risk_category: str
    threshold_used: float | None = None
    feature_count: int | None = None
    model_mode: str
    is_real_model_output: bool
    prediction_persisted: bool


class IntegratedResultSchema(BaseModel):
    integrated_risk_score: float
    integrated_risk_category: str
    dominant_driver: str
    method: str
    formula: str
    is_trained_integrated_model: bool
    prediction_persisted: bool
    interpretation: str


class ReportSection(BaseModel):
    heading: str
    content: str


class ReportGenerateResponse(BaseModel):
    province: str
    basin: str
    year: int
    month: int
    title: str
    generated_at: str
    report_type: str
    is_mock_report: bool
    source: str
    prediction_persisted: bool
    drought: DroughtResultSchema
    wildfire: WildfireResultSchema
    integrated: IntegratedResultSchema
    sections: list[ReportSection]
    markdown: str
    plain_text: str

