import json
import warnings
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.model_features import (
    WILDFIRE_EXPECTED_FEATURE_COUNT,
    WILDFIRE_FEATURE_COLUMNS,
    WILDFIRE_MODEL_NAME,
    WILDFIRE_MODEL_TARGET,
    WILDFIRE_MODEL_THRESHOLD,
    WILDFIRE_MODEL_USES_DROUGHT_SCORE,
    WILDFIRE_MODEL_USES_INTERACTION_FEATURES,
)


class WildfireArtifactError(Exception):
    pass


class WildfireArtifactMissingError(WildfireArtifactError):
    pass


class WildfireArtifactValidationError(WildfireArtifactError):
    pass


class WildfireModelArtifactLoader:
    def __init__(self, artifact_dir: str | None = None) -> None:
        backend_root = Path(__file__).resolve().parents[2]
        configured_dir = Path(
            artifact_dir or settings.wildfire_model_artifact_dir
        ).expanduser()
        self.artifact_dir = (
            configured_dir
            if configured_dir.is_absolute()
            else backend_root / configured_dir
        ).resolve()
        self._last_pipeline_warnings: list[str] = []

    def get_artifact_paths(self) -> dict[str, Path]:
        return {
            "pipeline": (
                self.artifact_dir
                / settings.wildfire_model_pipeline_filename
            ),
            "feature_columns": (
                self.artifact_dir
                / settings.wildfire_model_feature_columns_filename
            ),
            "metadata": (
                self.artifact_dir
                / settings.wildfire_model_meta_filename
            ),
        }

    def validate_artifact_files_exist(self) -> dict[str, str]:
        paths = self.get_artifact_paths()
        missing_paths = [
            str(path)
            for path in paths.values()
            if not path.is_file()
        ]
        if missing_paths:
            formatted_paths = "\n".join(
                f"- {path}" for path in missing_paths
            )
            raise WildfireArtifactMissingError(
                "Missing wildfire model artifact files:\n"
                f"{formatted_paths}"
            )

        return {name: str(path) for name, path in paths.items()}

    def load_feature_columns(self) -> list[str]:
        path = self.get_artifact_paths()["feature_columns"]
        self._require_file(path)
        data = self._load_json(path, "feature columns")

        if not isinstance(data, list):
            raise WildfireArtifactValidationError(
                "Wildfire feature columns artifact must contain a JSON list."
            )
        if any(not isinstance(column, str) for column in data):
            raise WildfireArtifactValidationError(
                "Every wildfire feature column must be a string."
            )
        if len(data) != WILDFIRE_EXPECTED_FEATURE_COUNT:
            raise WildfireArtifactValidationError(
                "Wildfire feature columns artifact contains "
                f"{len(data)} columns; expected "
                f"{WILDFIRE_EXPECTED_FEATURE_COUNT}."
            )

        return data

    def load_metadata(self) -> dict[str, Any]:
        path = self.get_artifact_paths()["metadata"]
        self._require_file(path)
        data = self._load_json(path, "metadata")
        if not isinstance(data, dict):
            raise WildfireArtifactValidationError(
                "Wildfire metadata artifact must contain a JSON object."
            )
        return data

    def validate_feature_columns_against_backend(self) -> dict[str, Any]:
        artifact_columns = self.load_feature_columns()
        if artifact_columns != WILDFIRE_FEATURE_COLUMNS:
            mismatch_index = self._find_first_mismatch(
                artifact_columns,
                WILDFIRE_FEATURE_COLUMNS,
            )
            artifact_column = self._column_at(
                artifact_columns,
                mismatch_index,
            )
            backend_column = self._column_at(
                WILDFIRE_FEATURE_COLUMNS,
                mismatch_index,
            )
            missing_columns = [
                column
                for column in WILDFIRE_FEATURE_COLUMNS
                if column not in artifact_columns
            ]
            extra_columns = [
                column
                for column in artifact_columns
                if column not in WILDFIRE_FEATURE_COLUMNS
            ]
            raise WildfireArtifactValidationError(
                "Wildfire artifact feature order does not match the backend. "
                f"First mismatch index: {mismatch_index}; "
                f"artifact column: {artifact_column!r}; "
                f"backend column: {backend_column!r}; "
                f"missing columns: {missing_columns}; "
                f"extra columns: {extra_columns}."
            )

        return {
            "feature_columns_count": len(artifact_columns),
            "feature_columns_match_backend": True,
        }

    def validate_metadata_against_backend(self) -> dict[str, Any]:
        metadata = self.load_metadata()
        expected_metadata = {
            "model_name": WILDFIRE_MODEL_NAME,
            "target": WILDFIRE_MODEL_TARGET,
            "threshold": WILDFIRE_MODEL_THRESHOLD,
            "uses_drought_score": WILDFIRE_MODEL_USES_DROUGHT_SCORE,
            "uses_interaction_features": (
                WILDFIRE_MODEL_USES_INTERACTION_FEATURES
            ),
            "feature_count": WILDFIRE_EXPECTED_FEATURE_COUNT,
        }
        mismatches = {
            key: {
                "artifact": metadata.get(key),
                "backend": expected_value,
            }
            for key, expected_value in expected_metadata.items()
            if metadata.get(key) != expected_value
        }
        if mismatches:
            raise WildfireArtifactValidationError(
                "Wildfire artifact metadata does not match backend "
                f"constants: {mismatches}"
            )

        return {
            "metadata_valid": True,
            **expected_metadata,
        }

    def load_pipeline_for_validation(self) -> Any:
        path = self.get_artifact_paths()["pipeline"]
        self._require_file(path)

        try:
            import joblib
        except ImportError as exc:
            raise WildfireArtifactValidationError(
                "joblib is required to validate the wildfire pipeline."
            ) from exc

        try:
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                pipeline = joblib.load(path)
        except Exception as exc:
            raise WildfireArtifactValidationError(
                f"Could not load wildfire pipeline artifact: {exc}"
            ) from exc

        self._last_pipeline_warnings = [
            f"{warning.category.__name__}: {warning.message}"
            for warning in caught_warnings
        ]
        return pipeline

    def validate_pipeline_interface(self) -> dict[str, Any]:
        pipeline = self.load_pipeline_for_validation()
        has_predict_proba = callable(
            getattr(pipeline, "predict_proba", None)
        )
        has_predict = callable(getattr(pipeline, "predict", None))
        if not has_predict_proba:
            raise WildfireArtifactValidationError(
                "Loaded wildfire pipeline does not provide predict_proba."
            )

        named_steps = getattr(pipeline, "named_steps", None)
        pipeline_steps = (
            list(named_steps.keys())
            if hasattr(named_steps, "keys")
            else []
        )
        return {
            "pipeline_loaded": True,
            "pipeline_has_predict_proba": has_predict_proba,
            "pipeline_has_predict": has_predict,
            "pipeline_type": (
                f"{type(pipeline).__module__}."
                f"{type(pipeline).__qualname__}"
            ),
            "pipeline_steps": pipeline_steps,
            "pipeline_warnings": list(self._last_pipeline_warnings),
        }

    def load_pipeline_for_inference(self) -> Any:
        self.validate_artifact_files_exist()
        self.validate_feature_columns_against_backend()
        self.validate_metadata_against_backend()
        pipeline = self.load_pipeline_for_validation()

        compatibility_warnings = [
            warning
            for warning in self._last_pipeline_warnings
            if "InconsistentVersionWarning" in warning
        ]
        if compatibility_warnings:
            raise WildfireArtifactValidationError(
                "Wildfire pipeline has scikit-learn compatibility "
                f"warnings: {compatibility_warnings}"
            )
        if not callable(getattr(pipeline, "predict_proba", None)):
            raise WildfireArtifactValidationError(
                "Loaded wildfire pipeline does not provide predict_proba."
            )

        return pipeline

    def validate_all(self, load_pipeline: bool = True) -> dict[str, Any]:
        paths = self.validate_artifact_files_exist()
        feature_validation = (
            self.validate_feature_columns_against_backend()
        )
        metadata_validation = self.validate_metadata_against_backend()
        pipeline_validation = (
            self.validate_pipeline_interface()
            if load_pipeline
            else {
                "pipeline_loaded": False,
                "pipeline_has_predict_proba": False,
                "pipeline_has_predict": False,
                "pipeline_type": None,
                "pipeline_steps": [],
                "pipeline_warnings": [],
            }
        )

        return {
            "artifact_dir": str(self.artifact_dir),
            "artifact_paths": paths,
            "files_exist": True,
            **feature_validation,
            **metadata_validation,
            **pipeline_validation,
            "real_inference_enabled": False,
            "message": (
                "Artifacts validated. Real inference is not enabled in "
                "B11.1."
            ),
        }

    def _require_file(self, path: Path) -> None:
        if not path.is_file():
            raise WildfireArtifactMissingError(
                f"Missing wildfire model artifact file: {path}"
            )

    def _load_json(self, path: Path, label: str) -> Any:
        try:
            with path.open("r", encoding="utf-8") as artifact_file:
                return json.load(artifact_file)
        except json.JSONDecodeError as exc:
            raise WildfireArtifactValidationError(
                f"Wildfire {label} artifact is not valid JSON: {path}"
            ) from exc
        except OSError as exc:
            raise WildfireArtifactValidationError(
                f"Could not read wildfire {label} artifact: {path}"
            ) from exc

    def _find_first_mismatch(
        self,
        artifact_columns: list[str],
        backend_columns: list[str],
    ) -> int:
        for index, (artifact_column, backend_column) in enumerate(
            zip(artifact_columns, backend_columns)
        ):
            if artifact_column != backend_column:
                return index
        return min(len(artifact_columns), len(backend_columns))

    def _column_at(
        self,
        columns: list[str],
        index: int,
    ) -> str | None:
        return columns[index] if index < len(columns) else None
