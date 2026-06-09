import csv
import json
from pathlib import Path
from typing import Any


class LocalDataService:
    REGIONS_FILENAME = "regions.json"
    DROUGHT_FILENAME = "drought_features.csv"
    WILDFIRE_FILENAME = "wildfire_features.csv"

    DROUGHT_REQUIRED_COLUMNS = {
        "region_id",
        "province",
        "basin",
        "year",
        "month",
        "temperature_avg_c",
        "precipitation_mm",
        "humidity_percent",
        "soil_moisture_index",
        "ndvi",
        "spi",
        "drought_risk_label",
    }

    WILDFIRE_REQUIRED_COLUMNS = {
        "region_id",
        "province",
        "basin",
        "year",
        "month",
        "temperature_avg_c",
        "humidity_percent",
        "wind_speed_kmh",
        "precipitation_mm",
        "vegetation_index",
        "drought_score",
        "wildfire_risk_label",
    }

    def __init__(self, data_dir: Path | None = None) -> None:
        self._data_dir = data_dir or Path(__file__).resolve().parents[1] / "data"

    def load_regions(self) -> list[dict[str, Any]]:
        regions_path = self._required_file(self.REGIONS_FILENAME)

        try:
            with regions_path.open("r", encoding="utf-8") as file:
                regions = json.load(file)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise RuntimeError(
                f"Local data file is not valid UTF-8 JSON: {regions_path}"
            ) from error

        if not isinstance(regions, list) or not all(
            isinstance(region, dict) for region in regions
        ):
            raise RuntimeError(
                f"Local regions file must contain a JSON array of objects: {regions_path}"
            )

        return regions

    def load_drought_features(self) -> list[dict[str, str]]:
        return self._load_csv(
            self.DROUGHT_FILENAME,
            self.DROUGHT_REQUIRED_COLUMNS,
        )

    def load_wildfire_features(self) -> list[dict[str, str]]:
        return self._load_csv(
            self.WILDFIRE_FILENAME,
            self.WILDFIRE_REQUIRED_COLUMNS,
        )

    def find_region(
        self,
        province: str,
        basin: str | None = None,
    ) -> dict[str, Any] | None:
        for region in self.load_regions():
            if not self._text_matches(region.get("province"), province):
                continue
            if basin is not None and not self._text_matches(
                region.get("basin"),
                basin,
            ):
                continue
            return region

        return None

    def find_drought_record(
        self,
        province: str,
        basin: str | None,
        year: int,
        month: int,
    ) -> dict[str, str] | None:
        return self._find_feature_record(
            self.load_drought_features(),
            province,
            basin,
            year,
            month,
        )

    def find_wildfire_record(
        self,
        province: str,
        basin: str | None,
        year: int,
        month: int,
    ) -> dict[str, str] | None:
        return self._find_feature_record(
            self.load_wildfire_features(),
            province,
            basin,
            year,
            month,
        )

    def _required_file(self, filename: str) -> Path:
        file_path = self._data_dir / filename
        if not file_path.is_file():
            raise RuntimeError(f"Required local data file is missing: {file_path}")
        return file_path

    def _load_csv(
        self,
        filename: str,
        required_columns: set[str],
    ) -> list[dict[str, str]]:
        csv_path = self._required_file(filename)

        try:
            with csv_path.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                headers = set(reader.fieldnames or [])
                missing_columns = required_columns - headers

                if missing_columns:
                    missing = ", ".join(sorted(missing_columns))
                    raise RuntimeError(
                        f"Local data file is missing required columns "
                        f"({missing}): {csv_path}"
                    )

                return [dict(row) for row in reader]
        except UnicodeDecodeError as error:
            raise RuntimeError(
                f"Local data file is not valid UTF-8 CSV: {csv_path}"
            ) from error

    def _find_feature_record(
        self,
        records: list[dict[str, str]],
        province: str,
        basin: str | None,
        year: int,
        month: int,
    ) -> dict[str, str] | None:
        for record in records:
            if not self._text_matches(record.get("province"), province):
                continue
            if basin is not None and not self._text_matches(
                record.get("basin"),
                basin,
            ):
                continue
            if self._safe_int(record.get("year")) != year:
                continue
            if self._safe_int(record.get("month")) != month:
                continue
            return record

        return None

    @staticmethod
    def _text_matches(value: object, expected: str) -> bool:
        return (
            isinstance(value, str)
            and value.strip().casefold() == expected.strip().casefold()
        )

    @staticmethod
    def _safe_int(value: str | None) -> int | None:
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None
