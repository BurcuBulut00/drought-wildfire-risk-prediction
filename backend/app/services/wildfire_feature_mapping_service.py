import math
from decimal import Decimal, InvalidOperation

from app.core.column_mapping import (
    FOREST_FIRE_DB_TO_MODEL_COLUMNS,
    FOREST_FIRE_IGNORED_DB_COLUMNS,
)
from app.core.model_features import (
    WILDFIRE_EXTERNAL_FEATURE_COLUMNS,
    WILDFIRE_FEATURE_COLUMNS,
)
from app.core.wildfire_interactions import add_interaction_features


DROUGHT_DEPENDENT_INTERACTION_COLUMNS = {
    "DroughtScore_x_FireSeason",
    "HotDryMonths_x_DroughtScore",
}


class WildfireFeatureMappingService:
    def map_db_row_to_model_features(self, raw_row: dict) -> dict:
        if not isinstance(raw_row, dict):
            raise ValueError("raw_row must be a dictionary.")

        return {
            model_column: self._normalize_value(raw_row[db_column])
            for db_column, model_column in FOREST_FIRE_DB_TO_MODEL_COLUMNS.items()
            if db_column in raw_row
        }

    def merge_external_features(
        self,
        mapped_features: dict,
        external_features: dict | None = None,
    ) -> dict:
        if not isinstance(mapped_features, dict):
            raise ValueError("mapped_features must be a dictionary.")
        if external_features is not None and not isinstance(
            external_features,
            dict,
        ):
            raise ValueError("external_features must be a dictionary or None.")

        merged_features = dict(mapped_features)
        if external_features:
            merged_features.update(
                {
                    key: self._normalize_value(value)
                    for key, value in external_features.items()
                }
            )

        return merged_features

    def validate_model_features(
        self,
        features: dict,
        require_external: bool = False,
    ) -> list[str]:
        if not isinstance(features, dict):
            raise ValueError("features must be a dictionary.")

        prepared_features = add_interaction_features(features)
        optional_columns = (
            set()
            if require_external
            else (
                set(WILDFIRE_EXTERNAL_FEATURE_COLUMNS)
                | DROUGHT_DEPENDENT_INTERACTION_COLUMNS
            )
        )
        return [
            column
            for column in WILDFIRE_FEATURE_COLUMNS
            if column not in optional_columns
            and (
                column not in prepared_features
                or prepared_features[column] is None
            )
        ]

    def build_ordered_feature_dict(
        self,
        features: dict,
        require_external: bool = False,
    ) -> dict:
        if not isinstance(features, dict):
            raise ValueError("features must be a dictionary.")

        prepared_features = add_interaction_features(features)
        missing_features = self.validate_model_features(
            prepared_features,
            require_external=require_external,
        )
        if require_external and missing_features:
            missing_list = ", ".join(missing_features)
            raise ValueError(f"Missing required wildfire features: {missing_list}")

        return {
            column: prepared_features[column]
            for column in WILDFIRE_FEATURE_COLUMNS
            if column in prepared_features
            and prepared_features[column] is not None
        }

    def find_unmapped_db_columns(self, raw_row: dict) -> list[str]:
        if not isinstance(raw_row, dict):
            raise ValueError("raw_row must be a dictionary.")

        known_columns = (
            set(FOREST_FIRE_DB_TO_MODEL_COLUMNS)
            | FOREST_FIRE_IGNORED_DB_COLUMNS
        )
        return sorted(set(raw_row) - known_columns)

    def _normalize_value(self, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return value
        if isinstance(value, Decimal):
            return self._decimal_to_number(value)
        if isinstance(value, str):
            stripped_value = value.strip()
            try:
                numeric_value = Decimal(stripped_value)
            except InvalidOperation:
                return value
            return self._decimal_to_number(numeric_value)

        return value

    def _decimal_to_number(self, value: Decimal) -> int | float:
        if not value.is_finite():
            return float(value)
        if value == value.to_integral_value():
            return int(value)

        numeric_value = float(value)
        return numeric_value if math.isfinite(numeric_value) else float(value)
