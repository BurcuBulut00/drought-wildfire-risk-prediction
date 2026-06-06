from pydantic import BaseModel, Field


class CombinedPredictionRequest(BaseModel):
    province: str = Field(..., examples=["Muğla"])
    basin: str = Field(..., examples=["Büyük Menderes"])
    year: int = Field(..., examples=[2024])
    month: int = Field(..., ge=1, le=12, examples=[7])


class DroughtPredictionResult(BaseModel):
    risk_score: float
    risk_label: str
    target: str


class WildfirePredictionResult(BaseModel):
    fire_occurrence_probability: float
    large_fire_probability: float
    burned_area_regime: str
    risk_level: str


class CombinedPredictionResponse(BaseModel):
    input: CombinedPredictionRequest
    drought: DroughtPredictionResult
    wildfire: WildfirePredictionResult
    main_factors: list[str]
    summary: str

