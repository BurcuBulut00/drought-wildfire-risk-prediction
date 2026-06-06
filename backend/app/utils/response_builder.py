from typing import Any


def build_success_response(data: Any) -> dict[str, Any]:
    return {
        "success": True,
        "data": data,
    }

