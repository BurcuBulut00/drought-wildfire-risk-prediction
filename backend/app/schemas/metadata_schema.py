from pydantic import BaseModel


class RegionItem(BaseModel):
    province: str
    basin: str
    lat: float
    lng: float


class MonthItem(BaseModel):
    value: int
    name: str

