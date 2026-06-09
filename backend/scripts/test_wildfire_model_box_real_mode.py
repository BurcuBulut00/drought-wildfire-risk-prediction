from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.model_features import (
    WILDFIRE_EXPECTED_FEATURE_COUNT,
    WILDFIRE_MODEL_THRESHOLD,
)
from app.model_box.wildfire_artifact_loader import (
    WildfireModelArtifactLoader,
)
from app.model_box.wildfire_model_box import (
    WildfireModelBox,
    WildfireModelNotConnectedError,
)
from app.services.drought_result_service import DroughtResultService
from app.services.forest_fire_feature_service import (
    ForestFireFeatureService,
)
from app.services.wildfire_feature_mapping_service import (
    WildfireFeatureMappingService,
)


class CountingArtifactLoader(WildfireModelArtifactLoader):
    def __init__(self) -> None:
        super().__init__()
        self.load_count = 0

    def load_pipeline_for_inference(self) -> Any:
        self.load_count += 1
        return super().load_pipeline_for_inference()


class FailingArtifactLoader(WildfireModelArtifactLoader):
    def load_pipeline_for_inference(self) -> Any:
        raise AssertionError("Mock mode attempted to load the real pipeline.")


def main() -> int:
    city = "Antalya"
    year = 2026
    month = 6

    raw_row = ForestFireFeatureService().get_feature_row(
        city,
        year,
        month,
    )
    drought = DroughtResultService().get_annual_drought_result(city, year)
    mapping_service = WildfireFeatureMappingService()
    mapped_features = mapping_service.map_db_row_to_model_features(raw_row)
    features = mapping_service.merge_external_features(
        mapped_features,
        {
            "Kuraklik_Olasilik_Skoru": drought[
                "kuraklik_olasilik_skoru"
            ],
        },
    )

    disabled_box = WildfireModelBox(mode="disabled")
    try:
        disabled_box.predict(features)
    except WildfireModelNotConnectedError:
        print("Disabled mode guard: PASS")
    else:
        raise AssertionError("Disabled mode did not block prediction.")

    mock_box = WildfireModelBox(
        mode="mock",
        artifact_loader=FailingArtifactLoader(),
    )
    mock_result = mock_box.predict(features)
    assert mock_result["model_mode"] == "mock"
    assert mock_result["is_real_model_output"] is False
    assert mock_result["feature_count"] == WILDFIRE_EXPECTED_FEATURE_COUNT
    assert mock_box.is_ready() is False
    try:
        mock_box.predict_real(features)
    except WildfireModelNotConnectedError:
        pass
    else:
        raise AssertionError("Mock mode allowed direct real inference.")
    print("Mock mode isolation: PASS")

    counting_loader = CountingArtifactLoader()
    real_box = WildfireModelBox(
        mode="real",
        artifact_loader=counting_loader,
    )
    assert real_box.is_ready() is False
    result = real_box.predict(features)
    cached_pipeline = real_box._get_pipeline()
    assert cached_pipeline is real_box._get_pipeline()
    assert counting_loader.load_count == 1

    assert result["feature_count"] == WILDFIRE_EXPECTED_FEATURE_COUNT
    assert result["model_mode"] == "real"
    assert result["model_ready"] is True
    assert result["is_real_model_output"] is True
    assert result["prediction_persisted"] is False
    assert result["threshold_used"] == WILDFIRE_MODEL_THRESHOLD
    assert 0 <= result["wildfire_probability"] <= 1
    assert 0 <= result["wildfire_risk_score"] <= 100
    assert result["wildfire_prediction_1_0"] in {0, 1}
    assert real_box.is_ready() is True

    print("Real mode test: PASS")
    print(f"Sample: {city} {year}/{month}")
    print(f"Feature count: {result['feature_count']}")
    print(f"Model mode: {result['model_mode']}")
    print(f"Model ready: {str(result['model_ready']).lower()}")
    print(f"Threshold used: {result['threshold_used']}")
    print(
        "Wildfire probability: "
        f"{result['wildfire_probability']:.8f}"
    )
    print(
        "Wildfire prediction 1/0: "
        f"{result['wildfire_prediction_1_0']}"
    )
    print(f"Wildfire risk score: {result['wildfire_risk_score']}")
    print(f"Risk category: {result['risk_category']}")
    print(
        "Prediction persisted: "
        f"{str(result['prediction_persisted']).lower()}"
    )
    print("Lazy pipeline load count: 1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
