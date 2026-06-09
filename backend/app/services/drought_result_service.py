import math
import unicodedata

from app.db.supabase_client import get_supabase_client


class DroughtResultDataAccessError(RuntimeError):
    pass


class DroughtResultNotFoundError(LookupError):
    pass


class InvalidDroughtScoreError(ValueError):
    pass


def normalize_city_name(value: str) -> str:
    normalized = value.strip().casefold().replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", normalized)
    return "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character) and character.isalnum()
    )


class DroughtResultService:
    def get_annual_drought_result(self, il: str, year: int) -> dict:
        if not isinstance(il, str) or not il.strip():
            raise ValueError("il must be a non-empty string.")

        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("year must be an integer.")

        client = get_supabase_client()

        try:
            response = (
                client.table("drought_risk_results")
                .select("id,il,year,drought_risk_score,risk_category")
                .eq("year", year)
                .execute()
            )
        except Exception as exc:
            raise DroughtResultDataAccessError(
                "Could not load drought results from Supabase."
            ) from exc

        requested_city = normalize_city_name(il)
        matching_row = next(
            (
                row
                for row in response.data or []
                if isinstance(row.get("il"), str)
                and normalize_city_name(row["il"]) == requested_city
            ),
            None,
        )

        if matching_row is None:
            raise DroughtResultNotFoundError(
                f"No drought result found for {il.strip()} in {year}."
            )

        raw_score = matching_row.get("drought_risk_score")
        if raw_score is None:
            raise InvalidDroughtScoreError(
                "drought_risk_score is missing from the drought result."
            )

        try:
            drought_risk_score = float(raw_score)
        except (TypeError, ValueError) as exc:
            raise InvalidDroughtScoreError(
                "drought_risk_score must be numeric."
            ) from exc

        if not math.isfinite(drought_risk_score):
            raise InvalidDroughtScoreError(
                "drought_risk_score must be a finite number."
            )

        if not 0 <= drought_risk_score <= 100:
            raise InvalidDroughtScoreError(
                "drought_risk_score must be between 0 and 100."
            )

        return {
            "id": int(matching_row["id"]),
            "il": str(matching_row["il"]),
            "year": int(matching_row["year"]),
            "drought_risk_score": drought_risk_score,
            "risk_category": matching_row.get("risk_category"),
            "kuraklik_olasilik_skoru": round(drought_risk_score / 100, 10),
            "source": "drought_risk_results",
        }
