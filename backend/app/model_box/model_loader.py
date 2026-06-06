from pathlib import Path
from typing import Any


class ModelLoader:
    def __init__(self, artifacts_root: Path | None = None) -> None:
        self.artifacts_root = artifacts_root or (
            Path(__file__).resolve().parents[1] / "artifacts"
        )

    def load(self, artifact_path: str) -> Any:
        # TODO: Load trained model artifacts from disk after the thesis models are finalized.
        # This intentionally returns None during the backend skeleton phase.
        _ = self.artifacts_root / artifact_path
        return None

