from __future__ import annotations

import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.model_box.wildfire_artifact_loader import (
    WildfireArtifactError,
    WildfireArtifactMissingError,
    WildfireModelArtifactLoader,
)


EXPECTED_SCIKIT_LEARN_VERSION = "1.6.1"
INCONSISTENT_VERSION_WARNING = "InconsistentVersionWarning"


def _get_scikit_learn_version() -> str:
    try:
        return version("scikit-learn")
    except PackageNotFoundError:
        return "not installed"


def _extract_original_versions(warnings: list[str]) -> list[str]:
    versions = set()
    for warning in warnings:
        versions.update(
            re.findall(r"from version ([0-9]+(?:\.[0-9]+)+)", warning)
        )
    return sorted(versions)


def main() -> int:
    loader = WildfireModelArtifactLoader()

    try:
        result = loader.validate_all(load_pipeline=True)
    except WildfireArtifactMissingError as exc:
        print("Wildfire model artifact validation: FAIL")
        print(str(exc))
        print(
            "Expected artifact files under "
            "backend/artifacts/wildfire/."
        )
        return 1
    except WildfireArtifactError as exc:
        print("Wildfire model artifact validation: FAIL")
        print(str(exc))
        return 1

    pipeline_warnings = result["pipeline_warnings"]
    compatibility_warnings = [
        warning
        for warning in pipeline_warnings
        if INCONSISTENT_VERSION_WARNING in warning
    ]
    if compatibility_warnings:
        current_version = _get_scikit_learn_version()
        original_versions = _extract_original_versions(
            compatibility_warnings
        )
        print("Wildfire model artifact validation: FAIL")
        print("Artifact structure and pipeline interface: PASS")
        print("scikit-learn runtime compatibility: FAIL")
        print(f"Current scikit-learn version: {current_version}")
        print(
            "Artifact scikit-learn version: "
            f"{', '.join(original_versions) or 'unknown'}"
        )
        print(
            "Expected compatible runtime version: "
            f"{EXPECTED_SCIKIT_LEARN_VERSION}"
        )
        print("InconsistentVersionWarning details:")
        for warning in compatibility_warnings:
            print(f"- {warning}")
        print(
            "Runtime compatibility must be fixed before B11.2 real "
            "inference integration."
        )
        return 1

    print("Wildfire model artifact validation: PASS")
    print(f"Artifact directory: {result['artifact_dir']}")
    print("Files exist: PASS")
    print(
        "Feature columns count: "
        f"{result['feature_columns_count']}"
    )
    print("Feature columns match backend: PASS")
    print("Metadata validation: PASS")
    print("Pipeline load: PASS")
    print(
        "predict_proba available: "
        f"{'PASS' if result['pipeline_has_predict_proba'] else 'FAIL'}"
    )
    print(f"Pipeline type: {result['pipeline_type']}")
    print(f"Pipeline steps: {result['pipeline_steps']}")

    if pipeline_warnings:
        print("Pipeline load warnings:")
        for warning in pipeline_warnings:
            print(f"- {warning}")
    else:
        print("Pipeline load warnings: none")

    print(
        "Real inference enabled: "
        f"{str(result['real_inference_enabled']).lower()}"
    )
    print(result["message"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
