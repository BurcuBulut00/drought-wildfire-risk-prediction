from pydantic import BaseModel, Field


class CombinedPredictionRequest(BaseModel):
    province: str = Field(..., examples=["Muğla"])
    basin: str = Field(..., examples=["Büyük Menderes"])
    year: int = Field(..., examples=[2024])
    month: int = Field(..., examples=[7])


class DroughtPredictionResult(BaseModel):
    risk_score: float
    risk_label: str
    target: str


class WildfirePredictionResult(BaseModel):
    fire_occurrence_probability: float
    large_fire_probability: float
    burned_area_regime: str
    risk_level: str


FeatureValue = str | int | float | bool | None


class LocalRegionData(BaseModel):
    region_id: str
    province: str
    basin: str
    geographic_region: str
    latitude: float
    longitude: float


class LocalFeaturesUsed(BaseModel):
    drought: dict[str, FeatureValue]
    wildfire: dict[str, FeatureValue]


class ModelFeatures(BaseModel):
    drought: dict[str, FeatureValue]
    wildfire: dict[str, FeatureValue]


class CombinedPredictionResponse(BaseModel):
    input: CombinedPredictionRequest
    drought: DroughtPredictionResult
    wildfire: WildfirePredictionResult
    main_factors: list[str]
    summary: str
    data_source: str | None = None
    region: LocalRegionData | None = None
    features_used: LocalFeaturesUsed | None = None
    model_features: ModelFeatures | None = None

