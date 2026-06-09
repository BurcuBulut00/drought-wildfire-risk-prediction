import json
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from app.db.supabase_client import get_supabase_client


class ForestFireFeatureDataAccessError(RuntimeError):
    pass


class ForestFireFeatureNotFoundError(LookupError):
    pass


class MultipleForestFireFeatureRowsError(RuntimeError):
    """Retained for compatibility; duplicates are resolved by default."""


def normalize_city_name(value: str) -> str:
    normalized = value.strip().casefold().replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", normalized)
    return "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character) and character.isalnum()
    )


class ForestFireFeatureService:
    def get_feature_row(self, il: str, year: int, month: int) -> dict:
        if not isinstance(il, str) or not il.strip():
            raise ValueError("il must be a non-empty string.")

        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("year must be an integer.")

        if (
            isinstance(month, bool)
            or not isinstance(month, int)
            or not 1 <= month <= 12
        ):
            raise ValueError("month must be an integer between 1 and 12.")

        client = get_supabase_client()

        try:
            response = (
                client.table("forest_fire_risk")
                .select("*")
                .eq("year", year)
                .eq("month", month)
                .execute()
            )
        except Exception as exc:
            raise ForestFireFeatureDataAccessError(
                "Could not load forest fire feature rows from Supabase."
            ) from exc

        requested_city = normalize_city_name(il)
        matching_rows = [
            row
            for row in response.data or []
            if isinstance(row.get("il"), str)
            and normalize_city_name(row["il"]) == requested_city
        ]

        if not matching_rows:
            raise ForestFireFeatureNotFoundError(
                f"Forest fire feature row not found for "
                f"{il.strip()} / {year} / {month}"
            )

        selected_row, duplicate_resolution = self._select_preferred_row(
            matching_rows
        )

        return {
            **selected_row,
            "source": "forest_fire_risk",
            "duplicate_count": len(matching_rows),
            "duplicate_resolution": duplicate_resolution,
        }

    def _select_preferred_row(
        self,
        rows: list[dict],
    ) -> tuple[dict, str]:
        if len(rows) == 1:
            return rows[0], "single_match"

        valid_id_rows: list[tuple[Decimal, dict]] = []
        for row in rows:
            numeric_id = self._parse_numeric_id(row.get("id"))
            if numeric_id is not None:
                valid_id_rows.append((numeric_id, row))

        if valid_id_rows:
            _, selected_row = max(
                valid_id_rows,
                key=lambda item: (
                    item[0],
                    self._stable_row_representation(item[1]),
                ),
            )
            return selected_row, "selected_latest_by_id"

        valid_created_at_rows: list[tuple[float, dict]] = []
        for row in rows:
            created_at = self._parse_created_at(row.get("created_at"))
            if created_at is not None:
                valid_created_at_rows.append((created_at, row))

        if valid_created_at_rows:
            _, selected_row = max(
                valid_created_at_rows,
                key=lambda item: (
                    item[0],
                    self._stable_row_representation(item[1]),
                ),
            )
            return selected_row, "selected_latest_by_created_at"

        selected_row = max(rows, key=self._stable_row_representation)
        return selected_row, "selected_by_stable_sort_fallback"

    def _parse_numeric_id(self, value: object) -> Decimal | None:
        if isinstance(value, bool) or value is None:
            return None

        try:
            numeric_id = Decimal(str(value))
        except (InvalidOperation, ValueError):
            return None

        return numeric_id if numeric_id.is_finite() else None

    def _parse_created_at(self, value: object) -> float | None:
        if isinstance(value, datetime):
            parsed_value = value
        elif isinstance(value, str):
            try:
                parsed_value = datetime.fromisoformat(
                    value.strip().replace("Z", "+00:00")
                )
            except ValueError:
                return None
        else:
            return None

        if parsed_value.tzinfo is None:
            parsed_value = parsed_value.replace(tzinfo=timezone.utc)

        return parsed_value.timestamp()

    def _stable_row_representation(self, row: dict) -> str:
        return json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False,
            default=str,
            separators=(",", ":"),
        )
