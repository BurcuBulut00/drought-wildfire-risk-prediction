import json
from pathlib import Path

from app.schemas.metadata_schema import MonthItem, RegionItem


class MetadataService:
    def __init__(self) -> None:
        self._data_dir = Path(__file__).resolve().parents[1] / "data"

    def get_regions(self) -> list[RegionItem]:
        regions_path = self._data_dir / "regions.json"
        with regions_path.open("r", encoding="utf-8") as file:
            regions = json.load(file)

        return [RegionItem(**region) for region in regions]

    def get_years(self) -> list[int]:
        return [2020, 2021, 2022, 2023, 2024]

    def get_months(self) -> list[MonthItem]:
        month_names = [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]
        return [
            MonthItem(value=index, name=name)
            for index, name in enumerate(month_names, start=1)
        ]

