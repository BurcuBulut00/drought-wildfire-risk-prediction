from typing import Literal

from pydantic import BaseModel, Field, field_validator


class LocationResolveRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class LocationResolveResponse(BaseModel):
    id: int
    il_adi: str
    latitude: float
    longitude: float
    distance_km: float
    source: str = "city_coordinates"


class AddressResolveRequest(BaseModel):
    address: str = Field(max_length=300)

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        normalized_value = value.strip()
        if not normalized_value:
            raise ValueError("address must not be empty.")
        return normalized_value


class AddressResolveResponse(BaseModel):
    input_type: Literal["address"]
    input_address: str
    resolved_il: str
    latitude: float
    longitude: float
    source: Literal["city_coordinates"]
    resolution_method: Literal["province_name_match"]
    geocoded_exact_address: Literal[False]
    used_city_center_coordinates: Literal[True]
    warning: str
