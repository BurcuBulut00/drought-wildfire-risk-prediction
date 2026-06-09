from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.model_features import (
    WILDFIRE_EXPECTED_FEATURE_COUNT,
    WILDFIRE_FEATURE_COLUMNS,
    WILDFIRE_INTERACTION_FEATURE_COLUMNS,
)
from app.model_box.wildfire_model_box import (
    WildfireModelBox,
    WildfireModelFeatureError,
    WildfireModelNotConnectedError,
)
from app.services.forest_fire_feature_service import (
    ForestFireFeatureService,
)
from app.services.wildfire_feature_mapping_service import (
    WildfireFeatureMappingService,
)


AUDIT_EXTERNAL_FEATURES = {
    "Kuraklik_Olasilik_Skoru": 0.3184,
}


def main() -> int:
    raw_row = ForestFireFeatureService().get_feature_row(
        "Antalya",
        2026,
        6,
    )
    mapping_service = WildfireFeatureMappingService()
    mapped_features = mapping_service.map_db_row_to_model_features(raw_row)
    features = mapping_service.merge_external_features(
        mapped_features,
        AUDIT_EXTERNAL_FEATURES,
    )
    features_before = deepcopy(features)

    disabled_box = WildfireModelBox()
    try:
        disabled_box.predict(features)
    except WildfireModelNotConnectedError as exc:
        print(f"Disabled mode: PASS ({exc})")
    else:
        raise AssertionError("Disabled mode did not block prediction.")

    mock_box = WildfireModelBox(mode="mock")
    ordered_features = mock_box.prepare_ordered_features(features)
    assert list(ordered_features) == WILDFIRE_FEATURE_COLUMNS
    assert len(ordered_features) == WILDFIRE_EXPECTED_FEATURE_COUNT
    assert all(
        feature in ordered_features
        for feature in WILDFIRE_INTERACTION_FEATURE_COLUMNS
    )
    assert "Kuraklik_Sentetik_Mi" not in ordered_features
    assert mock_box.validate_numeric_features(ordered_features) == []
    assert features == features_before

    mock_result = mock_box.predict(features)
    assert mock_result["model_ready"] is False
    assert mock_result["model_mode"] == "mock"
    assert mock_result["is_real_model_output"] is False
    assert (
        mock_result["feature_count"]
        == WILDFIRE_EXPECTED_FEATURE_COUNT
        == len(WILDFIRE_FEATURE_COLUMNS)
    )
    assert mock_result["prediction_persisted"] is False
    print(f"Mock mode: PASS ({mock_result})")

    invalid_features = dict(features)
    invalid_features["T2M_MAX"] = "not-a-number"
    try:
        mock_box.predict_mock(invalid_features)
    except WildfireModelFeatureError as exc:
        print(f"Invalid numeric feature detection: PASS ({exc})")
    else:
        raise AssertionError("Invalid numeric feature was not detected.")

    print("Input mutation check: PASS")
    print(
        "Interaction feature generation: PASS "
        f"({len(WILDFIRE_INTERACTION_FEATURE_COLUMNS)} features)"
    )
    print("No real model was loaded or executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
