from pydantic import BaseModel, Field


class DroughtResultRequest(BaseModel):
    il: str = Field(..., examples=["Antalya"], description="Province name (il)")
    year: int = Field(..., examples=[2026], description="Year")


class DroughtResultResponse(BaseModel):
    il: str = Field(..., description="Province name")
    year: int = Field(..., description="Year")
    drought_risk_score: float = Field(..., description="Drought risk score (0-100)")
    risk_category: str | None = Field(None, description="Risk category label")
    kuraklik_olasilik_skoru: float = Field(
        ..., description="Drought probability score (0-1)"
    )
    source_table: str = Field(
        default="drought_risk_results",
        description="Source table in Supabase",
    )
    model_executed: bool = Field(
        default=False,
        description="Always False — results are pre-computed, not generated on-demand",
    )
    prediction_persisted: bool = Field(
        default=False,
        description="Always False — no new predictions are stored",
    )


class DroughtAvailabilityResponse(BaseModel):
    available_years: list[int] = Field(..., description="Available years in database")
    available_cities: list[str] = Field(
        ..., description="Available city/province names"
    )
    total_results: int = Field(
        ..., description="Total number of stored drought results"
    )
