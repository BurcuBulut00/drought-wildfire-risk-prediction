from __future__ import annotations

import math
import sys
from pathlib import Path

from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.main import app


ANTALYA_REAL_PROBABILITY = 0.55359818


def _require_status(response, expected_status: int, label: str) -> dict:
    if response.status_code != expected_status:
        raise AssertionError(
            f"{label}: expected {expected_status}, got "
            f"{response.status_code}: {response.text}"
        )
    print(f"{label}: PASS ({expected_status})")
    return response.json()


def _assert_mock_prediction(payload: dict) -> None:
    assert payload["model_mode"] == "mock"
    assert payload["is_real_model_output"] is False
    assert payload["prediction_persisted"] is False
    assert len(payload["results"]) == 3

    for result in payload["results"]:
        assert result["model_ready"] is False
        assert result["model_mode"] == "mock"
        assert result["is_real_model_output"] is False
        assert result["prediction_persisted"] is False
        assert result["feature_count"] == 48
        assert "mock_wildfire_risk_score" in result
        assert "mock_risk_category" in result
        assert "wildfire_risk_score" not in result


def _assert_real_prediction(payload: dict) -> None:
    assert payload["model_mode"] == "real"
    assert payload["is_real_model_output"] is True
    assert payload["prediction_persisted"] is False
    assert len(payload["results"]) == 3

    for result in payload["results"]:
        assert result["model_ready"] is True
        assert result["model_mode"] == "real"
        assert result["model_name"] == "LogisticRegression"
        assert result["model_target"] == "Fire_Occurrence_1_0"
        assert result["is_real_model_output"] is True
        assert result["prediction_persisted"] is False
        assert result["feature_count"] == 48
        assert result["threshold_used"] == 0.4
        assert 0 <= result["wildfire_probability"] <= 1
        assert 0 <= result["wildfire_risk_score"] <= 100
        assert result["wildfire_prediction_1_0"] in {0, 1}
        assert result["risk_category"]
        assert "mock_wildfire_risk_score" not in result
        assert "mock_risk_category" not in result


def main() -> int:
    client = TestClient(app)
    previous_enabled = settings.wildfire_real_inference_enabled

    try:
        settings.wildfire_real_inference_enabled = False

        default_mock = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2026,
                    "start_month": 6,
                },
            ),
            200,
            "Default API mode remains mock",
        )
        _assert_mock_prediction(default_mock)

        explicit_mock = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "mock",
                },
            ),
            200,
            "Explicit mock mode",
        )
        _assert_mock_prediction(explicit_mock)

        real_disabled = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "real",
                },
            ),
            403,
            "Real mode blocked by config",
        )
        assert "disabled in backend configuration" in real_disabled["detail"]

        map_real_disabled = _require_status(
            client.post(
                "/predict/forest-fire/map",
                json={
                    "year": 2026,
                    "month": 6,
                    "include_unavailable": False,
                    "model_mode": "real",
                },
            ),
            403,
            "Map real mode blocked by config",
        )
        assert (
            "disabled in backend configuration"
            in map_real_disabled["detail"]
        )

        invalid_mode = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "invalid",
                },
            ),
            422,
            "Invalid model mode",
        )
        assert invalid_mode["detail"]

        settings.wildfire_real_inference_enabled = True

        real_prediction = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "real",
                },
            ),
            200,
            "Province real mode",
        )
        _assert_real_prediction(real_prediction)
        first_result = real_prediction["results"][0]
        assert math.isclose(
            first_result["wildfire_probability"],
            ANTALYA_REAL_PROBABILITY,
            rel_tol=0,
            abs_tol=1e-7,
        )

        by_location = _require_status(
            client.post(
                "/predict/forest-fire/by-location",
                json={
                    "latitude": 36.8841,
                    "longitude": 30.7056,
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "real",
                },
            ),
            200,
            "By-location real mode",
        )
        assert by_location["resolved_location"]["resolved_il"] == "Antalya"
        _assert_real_prediction(by_location["prediction"])

        by_address = _require_status(
            client.post(
                "/predict/forest-fire/by-address",
                json={
                    "address": "Antalya Konyaaltı Gürsu Mahallesi",
                    "start_year": 2026,
                    "start_month": 6,
                    "model_mode": "real",
                },
            ),
            200,
            "By-address real mode",
        )
        assert by_address["resolved_location"]["resolved_il"] == "Antalya"
        _assert_real_prediction(by_address["prediction"])

        map_result = _require_status(
            client.post(
                "/predict/forest-fire/map",
                json={
                    "year": 2026,
                    "month": 6,
                    "include_unavailable": False,
                    "model_mode": "real",
                },
            ),
            200,
            "Map real mode",
        )
        assert map_result["point_count"] > 0
        assert map_result["model_mode"] == "real"
        assert map_result["is_real_model_output"] is True
        assert map_result["prediction_persisted"] is False
        for point in map_result["points"]:
            assert point["model_mode"] == "real"
            assert point["is_real_model_output"] is True
            assert point["prediction_persisted"] is False
            assert point["feature_count"] == 48
            assert 0 <= point["wildfire_probability"] <= 1
            assert 0 <= point["wildfire_risk_score"] <= 100
            assert "mock_wildfire_risk_score" not in point

        no_fallback = _require_status(
            client.post(
                "/predict/forest-fire/next-3-months",
                json={
                    "il": "Antalya",
                    "start_year": 2099,
                    "start_month": 6,
                    "model_mode": "real",
                },
            ),
            404,
            "Real mode no-fallback",
        )
        assert "2099" in no_fallback["detail"]

        print(
            "Antalya 2026/6 real probability: "
            f"{first_result['wildfire_probability']:.8f}"
        )
        print(
            "Antalya 2026/6 real risk score: "
            f"{first_result['wildfire_risk_score']}"
        )
        print(f"Map real point count: {map_result['point_count']}")
        print("Wildfire API mode selection test: PASS")
        return 0
    finally:
        settings.wildfire_real_inference_enabled = previous_enabled


if __name__ == "__main__":
    raise SystemExit(main())
