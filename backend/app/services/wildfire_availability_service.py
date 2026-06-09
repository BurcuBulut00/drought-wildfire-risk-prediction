from app.db.supabase_client import get_supabase_client
from app.services.forest_fire_feature_service import normalize_city_name


class WildfireAvailabilityServiceError(Exception):
    pass


class WildfireAvailabilityNotFoundError(WildfireAvailabilityServiceError):
    pass


class WildfireAvailabilityDataAccessError(
    WildfireAvailabilityServiceError
):
    pass


class WildfireAvailabilityService:
    SOURCE_TABLES = [
        "forest_fire_risk",
        "drought_risk_results",
        "city_coordinates",
    ]

    def get_availability(self, year: int | None = None) -> dict:
        self._validate_year(year)
        client = get_supabase_client()

        try:
            forest_rows = (
                client.table("forest_fire_risk")
                .select("il,year,month")
                .execute()
                .data
                or []
            )
            drought_rows = (
                client.table("drought_risk_results")
                .select("il,year")
                .execute()
                .data
                or []
            )
            coordinate_rows = (
                client.table("city_coordinates")
                .select("id,il_adi,latitude,longitude")
                .execute()
                .data
                or []
            )
        except Exception as exc:
            raise WildfireAvailabilityDataAccessError(
                "Could not load wildfire availability data from Supabase."
            ) from exc

        valid_forest_rows = [
            row
            for row in forest_rows
            if self._is_valid_forest_row(row)
        ]
        if not valid_forest_rows:
            raise WildfireAvailabilityNotFoundError(
                "No wildfire feature availability data found."
            )

        available_years = sorted(
            {int(row["year"]) for row in valid_forest_rows}
        )
        if year is not None and year not in available_years:
            raise WildfireAvailabilityNotFoundError(
                f"No wildfire feature availability data found for {year}."
            )

        available_months_by_year = {
            str(available_year): sorted(
                {
                    int(row["month"])
                    for row in valid_forest_rows
                    if int(row["year"]) == available_year
                }
            )
            for available_year in available_years
        }

        cities = (
            self._build_city_availability(
                valid_forest_rows,
                drought_rows,
                coordinate_rows,
                year,
            )
            if year is not None
            else []
        )

        return {
            "source_tables": list(self.SOURCE_TABLES),
            "available_years": available_years,
            "available_months_by_year": available_months_by_year,
            "selected_year": year,
            "available_city_count": len(cities),
            "cities": cities,
            "model_mode": "mock",
            "is_real_model_output": False,
            "prediction_persisted": False,
            "warning": (
                "Availability endpoint is read-only. Wildfire predictions "
                "are mock-only until the real model is connected."
            ),
        }

    def _build_city_availability(
        self,
        forest_rows: list[dict],
        drought_rows: list[dict],
        coordinate_rows: list[dict],
        year: int,
    ) -> list[dict]:
        forest_cities: dict[str, dict] = {}
        for row in forest_rows:
            if int(row["year"]) != year:
                continue

            city_name = str(row["il"]).strip()
            normalized_city = normalize_city_name(city_name)
            city = forest_cities.setdefault(
                normalized_city,
                {"il": city_name, "available_months": set()},
            )
            city["available_months"].add(int(row["month"]))

        coordinates_by_city = self._build_coordinate_index(
            coordinate_rows
        )
        drought_cities = {
            normalize_city_name(str(row["il"]))
            for row in drought_rows
            if isinstance(row.get("il"), str)
            and self._safe_int(row.get("year")) == year
        }

        cities = []
        for normalized_city, city in forest_cities.items():
            coordinates = coordinates_by_city.get(normalized_city)
            cities.append(
                {
                    "il": city["il"],
                    "has_coordinates": coordinates is not None,
                    "latitude": (
                        coordinates["latitude"]
                        if coordinates is not None
                        else None
                    ),
                    "longitude": (
                        coordinates["longitude"]
                        if coordinates is not None
                        else None
                    ),
                    "available_months": sorted(
                        city["available_months"]
                    ),
                    "has_drought_result": (
                        normalized_city in drought_cities
                    ),
                }
            )

        return sorted(cities, key=lambda city: normalize_city_name(city["il"]))

    def _build_coordinate_index(
        self,
        coordinate_rows: list[dict],
    ) -> dict[str, dict]:
        coordinates_by_city: dict[str, dict] = {}
        for row in coordinate_rows:
            city_name = row.get("il_adi")
            if not isinstance(city_name, str):
                continue

            try:
                coordinates = {
                    "id": int(row["id"]),
                    "latitude": float(row["latitude"]),
                    "longitude": float(row["longitude"]),
                }
            except (KeyError, TypeError, ValueError):
                continue

            normalized_city = normalize_city_name(city_name)
            existing = coordinates_by_city.get(normalized_city)
            if existing is None or coordinates["id"] > existing["id"]:
                coordinates_by_city[normalized_city] = coordinates

        return coordinates_by_city

    def _is_valid_forest_row(self, row: dict) -> bool:
        if not isinstance(row.get("il"), str) or not row["il"].strip():
            return False

        year = self._safe_int(row.get("year"))
        month = self._safe_int(row.get("month"))
        return year is not None and month is not None and 1 <= month <= 12

    def _safe_int(self, value: object) -> int | None:
        if isinstance(value, bool) or value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _validate_year(self, year: int | None) -> None:
        if year is None:
            return
        if (
            isinstance(year, bool)
            or not isinstance(year, int)
            or not 2000 <= year <= 2100
        ):
            raise ValueError(
                "year must be an integer between 2000 and 2100."
            )
