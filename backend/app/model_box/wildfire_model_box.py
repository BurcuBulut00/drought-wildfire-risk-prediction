import math
from decimal import Decimal
from numbers import Real
from threading import Lock
from typing import Any

from app.core.model_features import (
    WILDFIRE_EXPECTED_FEATURE_COUNT,
    WILDFIRE_FEATURE_COLUMNS,
    WILDFIRE_MODEL_NAME,
    WILDFIRE_MODEL_TARGET,
    WILDFIRE_MODEL_THRESHOLD,
)
from app.core.wildfire_interactions import add_interaction_features
from app.model_box.wildfire_artifact_loader import (
    WildfireArtifactError,
    WildfireModelArtifactLoader,
)
from app.services.wildfire_feature_mapping_service import (
    WildfireFeatureMappingService,
)


class WildfireModelBoxError(Exception):
    pass


class WildfireModelNotConnectedError(WildfireModelBoxError):
    pass


class WildfireModelFeatureError(WildfireModelBoxError):
    pass


class WildfireModelInferenceError(WildfireModelBoxError):
    pass


class WildfireModelBox:
    SUPPORTED_MODES = {"disabled", "mock", "real"}

    def __init__(
        self,
        mode: str = "disabled",
        artifact_loader: WildfireModelArtifactLoader | None = None,
    ) -> None:
        if mode not in self.SUPPORTED_MODES:
            supported_modes = ", ".join(sorted(self.SUPPORTED_MODES))
            raise WildfireModelBoxError(
                f"Unsupported wildfire model mode: {mode}. "
                f"Supported modes: {supported_modes}."
            )

        self.mode = mode
        self._mapping_service = WildfireFeatureMappingService()
        self._artifact_loader = artifact_loader
        self._pipeline: Any | None = None
        self._pipeline_lock = Lock()

    def is_ready(self) -> bool:
        return self.mode == "real" and self._pipeline is not None

    def prepare_ordered_features(self, features: dict) -> dict:
        if not isinstance(features, dict):
            raise WildfireModelFeatureError(
                "Wildfire model features must be a dictionary."
        )

        try:
            enriched_features = add_interaction_features(dict(features))
            return self._mapping_service.build_ordered_feature_dict(
                enriched_features,
                require_external=True,
            )
        except ValueError as exc:
            raise WildfireModelFeatureError(str(exc)) from exc

    def validate_numeric_features(
        self,
        ordered_features: dict,
    ) -> list[str]:
        if not isinstance(ordered_features, dict):
            return list(WILDFIRE_FEATURE_COLUMNS)

        invalid_features = []
        for feature_name in WILDFIRE_FEATURE_COLUMNS:
            if feature_name not in ordered_features:
                invalid_features.append(feature_name)
                continue

            value = ordered_features[feature_name]
            if not self._is_finite_number(value):
                invalid_features.append(feature_name)

        return invalid_features

    def predict(self, features: dict) -> dict:
        if self.mode == "disabled":
            raise WildfireModelNotConnectedError(
                "Real wildfire model is not connected. "
                "Prediction is disabled."
            )
        if self.mode == "real":
            return self.predict_real(features)

        return self.predict_mock(features)

    def predict_mock(self, features: dict) -> dict:
        ordered_features = self.prepare_ordered_features(features)
        invalid_features = self.validate_numeric_features(ordered_features)
        if invalid_features:
            invalid_list = ", ".join(invalid_features)
            raise WildfireModelFeatureError(
                "Missing or non-numeric wildfire features: "
                f"{invalid_list}"
            )

        return {
            "model_ready": False,
            "model_mode": "mock",
            "is_real_model_output": False,
            "mock_wildfire_risk_score": 42.0,
            "mock_risk_category": "MOCK_ONLY",
            "feature_count": len(ordered_features),
            "prediction_persisted": False,
            "message": (
                "Mock output only. Real wildfire model is not connected yet."
            ),
        }

    def predict_real(self, features: dict) -> dict:
        if self.mode != "real":
            raise WildfireModelNotConnectedError(
                "Real wildfire inference requires model mode 'real'."
            )

        ordered_features = self.prepare_ordered_features(features)
        invalid_features = self.validate_numeric_features(ordered_features)
        if invalid_features:
            invalid_list = ", ".join(invalid_features)
            raise WildfireModelFeatureError(
                "Missing or non-numeric wildfire features: "
                f"{invalid_list}"
            )
        if len(ordered_features) != WILDFIRE_EXPECTED_FEATURE_COUNT:
            raise WildfireModelFeatureError(
                "Wildfire model input contains "
                f"{len(ordered_features)} features; expected "
                f"{WILDFIRE_EXPECTED_FEATURE_COUNT}."
            )

        try:
            import pandas as pd
        except ImportError as exc:
            raise WildfireModelInferenceError(
                "pandas is required for wildfire model inference."
            ) from exc

        model_input = pd.DataFrame(
            [ordered_features],
            columns=WILDFIRE_FEATURE_COLUMNS,
        )
        pipeline = self._get_pipeline()

        try:
            probabilities = pipeline.predict_proba(model_input)
        except Exception as exc:
            raise WildfireModelInferenceError(
                f"Wildfire predict_proba failed: {exc}"
            ) from exc

        probability = self._extract_positive_class_probability(
            pipeline,
            probabilities,
        )
        binary_prediction = int(
            probability >= WILDFIRE_MODEL_THRESHOLD
        )
        risk_score = round(probability * 100, 2)

        return {
            "model_ready": True,
            "model_mode": "real",
            "model_name": WILDFIRE_MODEL_NAME,
            "model_target": WILDFIRE_MODEL_TARGET,
            "feature_count": len(ordered_features),
            "threshold_used": WILDFIRE_MODEL_THRESHOLD,
            "wildfire_probability": probability,
            "wildfire_prediction_1_0": binary_prediction,
            "wildfire_risk_score": risk_score,
            "risk_category": self._risk_category(probability),
            "is_real_model_output": True,
            "prediction_persisted": False,
        }

    def _get_pipeline(self) -> Any:
        if self._pipeline is not None:
            return self._pipeline

        with self._pipeline_lock:
            if self._pipeline is not None:
                return self._pipeline

            loader = self._artifact_loader or WildfireModelArtifactLoader()
            self._artifact_loader = loader
            try:
                self._pipeline = loader.load_pipeline_for_inference()
            except WildfireArtifactError as exc:
                raise WildfireModelInferenceError(
                    f"Could not load validated wildfire pipeline: {exc}"
                ) from exc
        return self._pipeline

    def _extract_positive_class_probability(
        self,
        pipeline: Any,
        probabilities: Any,
    ) -> float:
        try:
            import numpy as np
        except ImportError as exc:
            raise WildfireModelInferenceError(
                "numpy is required for wildfire model inference."
            ) from exc

        probability_array = np.asarray(probabilities)
        if (
            probability_array.ndim != 2
            or probability_array.shape[0] != 1
            or probability_array.shape[1] < 2
        ):
            raise WildfireModelInferenceError(
                "Wildfire predict_proba returned an invalid shape: "
                f"{probability_array.shape}."
            )

        classes = np.asarray(getattr(pipeline, "classes_", []))
        positive_class_indexes = np.flatnonzero(classes == 1)
        if positive_class_indexes.size != 1:
            raise WildfireModelInferenceError(
                "Wildfire pipeline must expose exactly one positive "
                "class labeled 1."
            )

        positive_class_index = int(positive_class_indexes[0])
        if positive_class_index >= probability_array.shape[1]:
            raise WildfireModelInferenceError(
                "Wildfire predict_proba output does not contain the "
                "positive class column."
            )

        probability = float(
            probability_array[0, positive_class_index]
        )
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise WildfireModelInferenceError(
                "Wildfire positive-class probability must be finite and "
                "between 0 and 1."
            )
        return probability

    def _risk_category(self, probability: float) -> str:
        if probability < 0.25:
            return "Düşük Risk"
        if probability < 0.50:
            return "Orta Risk"
        if probability < 0.75:
            return "Yüksek Risk"
        return "Kritik Risk"

    def _is_finite_number(self, value: object) -> bool:
        if isinstance(value, bool):
            return False
        if isinstance(value, Decimal):
            return value.is_finite()
        if isinstance(value, Real):
            return math.isfinite(float(value))
        return False
