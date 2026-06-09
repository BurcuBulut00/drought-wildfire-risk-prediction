from pydantic import BaseModel, Field


class CombinedPredictionRequest(BaseModel):
    province: str = Field(..., examples=["Muğla"])
    basin: str = Field(..., examples=["Büyük Menderes"])
    year: int = Field(..., examples=[2024])
    month: int = Field(..., examples=[7])
    model_mode: str | None = Field("real", examples=["real", "mock"], description="'real' to use real wildfire inference")


class DroughtPredictionResult(BaseModel):
    drought_risk_score: float
    risk_category: str | None
    kuraklik_olasilik_skoru: float
    model_executed: bool = False
    prediction_persisted: bool = False
    source_table: str = Field(default="drought_risk_results")


class WildfirePredictionResult(BaseModel):
    wildfire_probability: float
    wildfire_risk_score: float
    wildfire_prediction_1_0: int
    risk_category: str | None
    threshold_used: float | None = None
    feature_count: int | None = None
    model_mode: str
    is_real_model_output: bool
    prediction_persisted: bool = False


class IntegratedPredictionResult(BaseModel):
    integrated_risk_score: float
    integrated_risk_category: str
    dominant_driver: str
    method: str = Field(default="transparent_rule_based_synthesis")
    formula: str = Field(default="(drought_risk_score + wildfire_risk_score) / 2")
    is_trained_integrated_model: bool = False
    prediction_persisted: bool = False
    interpretation: str | None = None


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
    integrated: IntegratedPredictionResult
    main_factors: list[str] = []
    summary: str | None = None
    data_source: str | None = None
    region: LocalRegionData | None = None
    features_used: LocalFeaturesUsed | None = None
    model_features: ModelFeatures | None = None

