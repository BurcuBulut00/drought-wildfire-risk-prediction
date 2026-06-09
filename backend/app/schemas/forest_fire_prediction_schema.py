from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.location_schema import AddressResolveResponse


ForestFireModelMode = Literal["mock", "real"]


class ForestFireNext3MonthsRequest(BaseModel):
    il: str
    start_year: int = Field(ge=2000, le=2100)
    start_month: int = Field(ge=1, le=12)
    model_mode: ForestFireModelMode = "mock"

    @field_validator("il")
    @classmethod
    def validate_il(cls, value: str) -> str:
        normalized_value = value.strip()
        if not normalized_value:
            raise ValueError("il must not be empty.")
        return normalized_value


class ForestFireByLocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    start_year: int = Field(ge=2000, le=2100)
    start_month: int = Field(ge=1, le=12)
    model_mode: ForestFireModelMode = "mock"


class ForestFireByAddressRequest(BaseModel):
    address: str = Field(max_length=300)
    start_year: int = Field(ge=2000, le=2100)
    start_month: int = Field(ge=1, le=12)
    model_mode: ForestFireModelMode = "mock"

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        normalized_value = value.strip()
        if not normalized_value:
            raise ValueError("address must not be empty.")
        return normalized_value


class ForestFireTargetMonth(BaseModel):
    year: int
    month: int


class ForestFireMonthlyPredictionBase(BaseModel):
    il: str
    year: int
    month: int
    drought_risk_score: float
    drought_risk_category: str
    kuraklik_olasilik_skoru: float
    kuraklik_sentetik_mi: Literal[0]
    feature_count: int
    duplicate_count: int | None = None
    duplicate_resolution: str | None = None


class ForestFireMonthlyMockPrediction(
    ForestFireMonthlyPredictionBase
):
    model_ready: Literal[False]
    model_mode: Literal["mock"]
    is_real_model_output: Literal[False]
    mock_wildfire_risk_score: float
    mock_risk_category: Literal["MOCK_ONLY"]
    prediction_persisted: Literal[False]
    message: str


class ForestFireMonthlyRealPrediction(
    ForestFireMonthlyPredictionBase
):
    model_ready: Literal[True]
    model_mode: Literal["real"]
    model_name: Literal["LogisticRegression"]
    model_target: Literal["Fire_Occurrence_1_0"]
    threshold_used: float
    wildfire_probability: float
    wildfire_prediction_1_0: Literal[0, 1]
    wildfire_risk_score: float
    risk_category: str
    is_real_model_output: Literal[True]
    prediction_persisted: Literal[False]


ForestFireMonthlyPrediction = Annotated[
    ForestFireMonthlyMockPrediction | ForestFireMonthlyRealPrediction,
    Field(discriminator="model_mode"),
]


class ForestFireNext3MonthsResponse(BaseModel):
    il: str
    start_year: int
    start_month: int
    target_months: list[ForestFireTargetMonth]
    results: list[ForestFireMonthlyPrediction]
    model_mode: ForestFireModelMode
    is_real_model_output: bool
    prediction_persisted: Literal[False]
    warning: str


class ResolvedLocationInfo(BaseModel):
    resolved_il: str
    latitude: float
    longitude: float
    distance_km: float
    source: Literal["city_coordinates"]


class ForestFireByLocationResponse(BaseModel):
    resolved_location: ResolvedLocationInfo
    prediction: ForestFireNext3MonthsResponse


class ForestFireByAddressResponse(BaseModel):
    resolved_location: AddressResolveResponse
    prediction: ForestFireNext3MonthsResponse


class ForestFireAvailabilityCity(BaseModel):
    il: str
    has_coordinates: bool
    latitude: float | None = None
    longitude: float | None = None
    available_months: list[int]
    has_drought_result: bool


class ForestFireAvailabilityResponse(BaseModel):
    source_tables: list[str]
    available_years: list[int]
    available_months_by_year: dict[str, list[int]]
    selected_year: int | None = None
    available_city_count: int
    cities: list[ForestFireAvailabilityCity]
    model_mode: Literal["mock"]
    is_real_model_output: Literal[False]
    prediction_persisted: Literal[False]
    warning: str


class ForestFireMapRequest(BaseModel):
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    include_unavailable: bool = False
    model_mode: ForestFireModelMode = "mock"


class ForestFireMapPointBase(BaseModel):
    il: str
    latitude: float
    longitude: float
    year: int
    month: int
    drought_risk_score: float
    drought_risk_category: str
    kuraklik_olasilik_skoru: float
    kuraklik_sentetik_mi: Literal[0]
    feature_count: int
    duplicate_count: int | None = None
    duplicate_resolution: str | None = None


class ForestFireMapMockPoint(ForestFireMapPointBase):
    model_ready: Literal[False]
    model_mode: Literal["mock"]
    is_real_model_output: Literal[False]
    mock_wildfire_risk_score: float
    mock_risk_category: Literal["MOCK_ONLY"]
    prediction_persisted: Literal[False]


class ForestFireMapRealPoint(ForestFireMapPointBase):
    model_ready: Literal[True]
    model_mode: Literal["real"]
    model_name: Literal["LogisticRegression"]
    model_target: Literal["Fire_Occurrence_1_0"]
    threshold_used: float
    wildfire_probability: float
    wildfire_prediction_1_0: Literal[0, 1]
    wildfire_risk_score: float
    risk_category: str
    is_real_model_output: Literal[True]
    prediction_persisted: Literal[False]


ForestFireMapPoint = Annotated[
    ForestFireMapMockPoint | ForestFireMapRealPoint,
    Field(discriminator="model_mode"),
]


class ForestFireMapSkippedItem(BaseModel):
    il: str
    reason: str


class ForestFireMapResponse(BaseModel):
    year: int
    month: int
    point_count: int
    skipped_count: int
    points: list[ForestFireMapPoint]
    skipped: list[ForestFireMapSkippedItem]
    model_mode: ForestFireModelMode
    is_real_model_output: bool
    prediction_persisted: Literal[False]
    warning: str
