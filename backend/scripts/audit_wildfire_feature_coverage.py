from __future__ import annotations

import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.column_mapping import FOREST_FIRE_DB_TO_MODEL_COLUMNS
from app.core.model_features import (
    WILDFIRE_BASE_FEATURE_COLUMNS,
    WILDFIRE_DB_ONLY_CONTEXT_COLUMNS,
    WILDFIRE_EXPECTED_FEATURE_COUNT,
    WILDFIRE_EXTERNAL_FEATURE_COLUMNS,
    WILDFIRE_FEATURE_COLUMNS,
    WILDFIRE_IDENTIFIER_COLUMNS,
    WILDFIRE_INTERACTION_FEATURE_COLUMNS,
    WILDFIRE_TARGET_COLUMNS,
)
from app.core.wildfire_interactions import add_interaction_features
from app.services.forest_fire_feature_service import (
    ForestFireFeatureService,
)
from app.services.wildfire_feature_mapping_service import (
    WildfireFeatureMappingService,
)


SAMPLES = [
    ("Antalya", 2026, 6),
    ("Antalya", 2026, 7),
    ("Izmir", 2026, 6),
    ("Mugla", 2026, 6),
    ("Adana", 2026, 6),
]

AUDIT_EXTERNAL_FEATURES = {
    "Kuraklik_Olasilik_Skoru": 0.3184,
}

DOMINANT_TREE_FEATURE_PREFIX = "Dominant_Agac_Tipi_"
NON_MODEL_COLUMNS = (
    set(WILDFIRE_IDENTIFIER_COLUMNS)
    | set(WILDFIRE_DB_ONLY_CONTEXT_COLUMNS)
    | {"Kuraklik_Sentetik_Mi"}
)


def _format_list(values: list[str]) -> str:
    return repr(values)


def audit_sample(
    city: str,
    year: int,
    month: int,
    feature_service: ForestFireFeatureService,
    mapping_service: WildfireFeatureMappingService,
) -> dict | None:
    sample_name = f"{city} / {year} / {month}"
    print(f"Sample: {sample_name}")

    try:
        raw_row = feature_service.get_feature_row(city, year, month)
    except Exception as exc:
        print(f"Status: unavailable ({type(exc).__name__}: {exc})")
        print()
        return None

    mapped_features = mapping_service.map_db_row_to_model_features(raw_row)
    missing_without_external = mapping_service.validate_model_features(
        mapped_features,
        require_external=False,
    )
    merged_features = mapping_service.merge_external_features(
        mapped_features,
        AUDIT_EXTERNAL_FEATURES,
    )
    enriched_features = add_interaction_features(merged_features)
    missing_with_external = mapping_service.validate_model_features(
        enriched_features,
        require_external=True,
    )
    ordered_features = mapping_service.build_ordered_feature_dict(
        enriched_features,
        require_external=True,
    )

    target_columns = sorted(
        set(ordered_features).intersection(WILDFIRE_TARGET_COLUMNS)
    )
    identifier_columns = sorted(
        set(ordered_features).intersection(WILDFIRE_IDENTIFIER_COLUMNS)
    )
    excluded_columns_present = sorted(
        set(ordered_features).intersection(NON_MODEL_COLUMNS)
    )
    raw_columns_casefolded = {column.casefold() for column in raw_row}
    missing_context_columns = [
        column
        for column in WILDFIRE_DB_ONLY_CONTEXT_COLUMNS
        if column.casefold() not in raw_columns_casefolded
    ]
    dominant_tree_features = sorted(
        feature
        for feature in mapped_features
        if feature.startswith(DOMINANT_TREE_FEATURE_PREFIX)
    )
    generated_interactions = [
        feature
        for feature in WILDFIRE_INTERACTION_FEATURE_COLUMNS
        if feature in enriched_features
    ]
    unmapped_columns = mapping_service.find_unmapped_db_columns(raw_row)

    print(f"Raw DB column count: {len(raw_row)}")
    print(f"Mapped base feature count: {len(mapped_features)}")
    print(f"Duplicate count: {raw_row.get('duplicate_count')}")
    print(f"Duplicate resolution: {raw_row.get('duplicate_resolution')}")
    print(
        "Missing required before external drought merge "
        "(external=False): "
        f"{_format_list(missing_without_external)}"
    )
    print(
        "Interaction features generated: "
        f"{len(generated_interactions)} "
        f"{_format_list(generated_interactions)}"
    )
    print(
        "Missing required after external drought merge: "
        f"{_format_list(missing_with_external)}"
    )
    print(f"Ordered feature count: {len(ordered_features)}")
    print(
        "Missing optional DB-only/context columns: "
        f"{_format_list(missing_context_columns)}"
    )
    print(
        "Dominant tree one-hot features present: "
        f"{_format_list(dominant_tree_features)}"
    )
    print(
        "Target columns accidentally included: "
        f"{_format_list(target_columns)}"
    )
    print(
        "Identifier columns accidentally included: "
        f"{_format_list(identifier_columns)}"
    )
    print(
        "Non-model metadata/context columns included: "
        f"{_format_list(excluded_columns_present)}"
    )
    print(f"Unmapped DB columns: {_format_list(unmapped_columns)}")
    print()

    return {
        "sample": sample_name,
        "raw_column_count": len(raw_row),
        "mapped_feature_count": len(mapped_features),
        "duplicate_count": raw_row.get("duplicate_count"),
        "duplicate_resolution": raw_row.get("duplicate_resolution"),
        "generated_interactions": generated_interactions,
        "missing_without_external": missing_without_external,
        "missing_with_external": missing_with_external,
        "ordered_feature_count": len(ordered_features),
        "missing_context_columns": missing_context_columns,
        "target_columns": target_columns,
        "identifier_columns": identifier_columns,
        "excluded_columns_present": excluded_columns_present,
        "unmapped_columns": unmapped_columns,
    }


def main() -> int:
    feature_service = ForestFireFeatureService()
    mapping_service = WildfireFeatureMappingService()

    print("Wildfire Feature Coverage Audit")
    print("=" * 31)
    print(f"Expected model feature count: {WILDFIRE_EXPECTED_FEATURE_COUNT}")
    print(f"Configured model feature count: {len(WILDFIRE_FEATURE_COLUMNS)}")
    print(f"Configured base feature count: {len(WILDFIRE_BASE_FEATURE_COLUMNS)}")
    print(
        "Configured interaction feature count: "
        f"{len(WILDFIRE_INTERACTION_FEATURE_COLUMNS)}"
    )
    print(
        "Configured optional DB-only/context column count: "
        f"{len(WILDFIRE_DB_ONLY_CONTEXT_COLUMNS)}"
    )
    print(f"Configured DB mapping count: {len(FOREST_FIRE_DB_TO_MODEL_COLUMNS)}")
    print(
        "Audit-only explicit external features: "
        f"{_format_list(WILDFIRE_EXTERNAL_FEATURE_COLUMNS)}"
    )
    print()

    results = [
        result
        for city, year, month in SAMPLES
        if (
            result := audit_sample(
                city,
                year,
                month,
                feature_service,
                mapping_service,
            )
        )
        is not None
    ]

    print("Audit Summary")
    print("-------------")
    print(f"Requested samples: {len(SAMPLES)}")
    print(f"Available samples audited: {len(results)}")
    print(f"Unavailable samples: {len(SAMPLES) - len(results)}")

    consistently_missing = (
        sorted(
            set.intersection(
                *(
                    set(result["missing_with_external"])
                    for result in results
                )
            )
        )
        if results
        else []
    )
    print(
        "Consistently missing required model features after drought merge "
        "and interaction generation: "
        f"{_format_list(consistently_missing)}"
    )

    failures = [
        result["sample"]
        for result in results
        if result["missing_with_external"]
        or result["ordered_feature_count"] != WILDFIRE_EXPECTED_FEATURE_COUNT
        or len(result["generated_interactions"])
        != len(WILDFIRE_INTERACTION_FEATURE_COLUMNS)
        or result["target_columns"]
        or result["identifier_columns"]
        or result["excluded_columns_present"]
    ]
    if len(WILDFIRE_FEATURE_COLUMNS) != WILDFIRE_EXPECTED_FEATURE_COUNT:
        failures.append("configured feature list")

    if failures:
        print(f"Audit status: FAIL ({_format_list(failures)})")
        return 1

    if len(results) != len(SAMPLES):
        print("Audit status: INCOMPLETE (one or more samples unavailable)")
        return 1

    print("Audit status: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
