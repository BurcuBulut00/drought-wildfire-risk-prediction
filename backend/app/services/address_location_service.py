import re
import unicodedata

from app.db.supabase_client import get_supabase_client


class AddressLocationServiceError(Exception):
    pass


class AddressLocationNotFoundError(AddressLocationServiceError):
    pass


class AddressLocationDataAccessError(AddressLocationServiceError):
    pass


def normalize_address_text(value: str) -> str:
    normalized = value.strip().casefold().replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", normalized)
    without_accents = "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return " ".join(re.findall(r"[a-z0-9]+", without_accents))


class AddressLocationService:
    def resolve_address_to_city(self, address: str) -> dict:
        if not isinstance(address, str) or not address.strip():
            raise ValueError("address must be a non-empty string.")
        if len(address) > 300:
            raise ValueError("address must be at most 300 characters.")

        client = get_supabase_client()
        try:
            response = (
                client.table("city_coordinates")
                .select("id,il_adi,latitude,longitude")
                .execute()
            )
        except Exception as exc:
            raise AddressLocationDataAccessError(
                "Could not load city coordinates from Supabase."
            ) from exc

        rows = response.data or []
        if not rows:
            raise AddressLocationNotFoundError(
                "No city coordinates found in city_coordinates table."
            )

        normalized_address = normalize_address_text(address)
        matches_by_city: dict[str, tuple[int, dict]] = {}
        for row in rows:
            city_name = row.get("il_adi")
            if not isinstance(city_name, str):
                continue

            normalized_city = normalize_address_text(city_name)
            if not normalized_city:
                continue

            city_pattern = rf"(?:^| ){re.escape(normalized_city)}(?: |$)"
            if re.search(city_pattern, normalized_address) is None:
                continue

            try:
                resolved_row = {
                    "id": int(row["id"]),
                    "il_adi": city_name,
                    "latitude": float(row["latitude"]),
                    "longitude": float(row["longitude"]),
                }
            except (KeyError, TypeError, ValueError):
                continue

            existing = matches_by_city.get(normalized_city)
            if existing is None or resolved_row["id"] > existing[0]:
                matches_by_city[normalized_city] = (
                    resolved_row["id"],
                    resolved_row,
                )

        if not matches_by_city:
            raise AddressLocationNotFoundError(
                "Could not resolve province from address. Please include "
                "the province name or use coordinate-based location input."
            )

        if len(matches_by_city) > 1:
            raise AddressLocationNotFoundError(
                "Multiple province names were detected in the address. "
                "Please provide one province name or use coordinate-based "
                "location input."
            )

        _, city = next(iter(matches_by_city.values()))
        return {
            "input_type": "address",
            "input_address": address.strip(),
            "resolved_il": city["il_adi"],
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "source": "city_coordinates",
            "resolution_method": "province_name_match",
            "geocoded_exact_address": False,
            "used_city_center_coordinates": True,
            "warning": (
                "Address was resolved at province level using local "
                "city_coordinates data. Exact address geocoding is not "
                "enabled."
            ),
        }
