import math
from numbers import Real

from app.db.supabase_client import get_supabase_client


class LocationDataAccessError(RuntimeError):
    pass


class NoCityCoordinatesError(RuntimeError):
    pass


class LocationService:
    def get_city_coordinates(self) -> list[dict]:
        client = get_supabase_client()

        try:
            response = (
                client.table("city_coordinates")
                .select("id,il_adi,latitude,longitude")
                .execute()
            )
        except Exception as exc:
            raise LocationDataAccessError(
                "Could not load city coordinates from Supabase."
            ) from exc

        rows = response.data or []
        if not rows:
            raise NoCityCoordinatesError(
                "No city coordinates found in city_coordinates table."
            )

        return rows

    def resolve_nearest_city(
        self,
        latitude: float,
        longitude: float,
    ) -> dict:
        self._validate_coordinates(latitude, longitude)
        cities = self.get_city_coordinates()

        nearest_city = min(
            cities,
            key=lambda city: self._haversine_distance_km(
                latitude,
                longitude,
                float(city["latitude"]),
                float(city["longitude"]),
            ),
        )
        distance_km = self._haversine_distance_km(
            latitude,
            longitude,
            float(nearest_city["latitude"]),
            float(nearest_city["longitude"]),
        )

        return {
            "id": int(nearest_city["id"]),
            "il_adi": str(nearest_city["il_adi"]),
            "latitude": float(nearest_city["latitude"]),
            "longitude": float(nearest_city["longitude"]),
            "distance_km": round(distance_km, 3),
        }

    def _validate_coordinates(
        self,
        latitude: float,
        longitude: float,
    ) -> None:
        if (
            isinstance(latitude, bool)
            or not isinstance(latitude, Real)
            or not math.isfinite(latitude)
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Latitude must be a finite number between -90 and 90.")

        if (
            isinstance(longitude, bool)
            or not isinstance(longitude, Real)
            or not math.isfinite(longitude)
            or not -180 <= longitude <= 180
        ):
            raise ValueError(
                "Longitude must be a finite number between -180 and 180."
            )

    def _haversine_distance_km(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        earth_radius_km = 6371.0088
        lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(
            math.radians,
            (lat1, lon1, lat2, lon2),
        )
        delta_lat = lat2_rad - lat1_rad
        delta_lon = lon2_rad - lon1_rad

        haversine = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1_rad)
            * math.cos(lat2_rad)
            * math.sin(delta_lon / 2) ** 2
        )
        haversine = min(1.0, max(0.0, haversine))
        return 2 * earth_radius_km * math.asin(math.sqrt(haversine))
