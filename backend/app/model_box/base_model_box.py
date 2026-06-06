from abc import ABC, abstractmethod
from typing import Any


class BaseModelBox(ABC):
    """Interface for future trained model wrappers."""

    def __init__(self) -> None:
        self.model: Any | None = None

    @abstractmethod
    def predict(self, input_data: Any) -> Any:
        """Run a model prediction against prepared input data."""

