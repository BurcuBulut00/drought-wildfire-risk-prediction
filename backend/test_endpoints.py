#!/usr/bin/env python
import requests
import json
import sys

base_url = "http://127.0.0.1:8000"

tests_passed = 0
tests_failed = 0

def test_endpoint(name, method, endpoint, payload=None, expected_status=200, timeout_seconds=5):
    global tests_passed, tests_failed
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"{'='*60}")
    try:
        if method == "GET":
            resp = requests.get(f"{base_url}{endpoint}", timeout=timeout_seconds)
        else:
            resp = requests.post(f"{base_url}{endpoint}", json=payload, timeout=timeout_seconds)
        
        print(f"Status: {resp.status_code} (expected {expected_status})")
        data = resp.json()
        
        if resp.status_code == expected_status:
            print("[OK] Status code OK")
            tests_passed += 1
        else:
            print("[FAIL] Status code MISMATCH")
            tests_failed += 1
        
        print(f"\nResponse:\n{json.dumps(data, indent=2, default=str)}")
        return data
    except Exception as e:
        print(f"[ERROR] {e}")
        tests_failed += 1
        return None

# Test 1: Health check
test_endpoint("Health Check", "GET", "/health", expected_status=200)

# Test 2: Drought result - valid
drought_data = test_endpoint(
    "Drought Result (Antalya 2026)",
    "POST",
    "/predict/drought/result",
    {"il": "Antalya", "year": 2026},
    expected_status=200
)

if drought_data:
    print("\nDrought result details:")
    print(f"  drought_risk_score: {drought_data.get('drought_risk_score')}")
    print(f"  risk_category: {drought_data.get('risk_category')}")
    print(f"  model_executed: {drought_data.get('model_executed')}")
    print(f"  prediction_persisted: {drought_data.get('prediction_persisted')}")

# Test 3: Wildfire prediction - real mode
wildfire_data = test_endpoint(
    "Wildfire Next-3-Months (Antalya 2026/6 Real)",
    "POST",
    "/predict/forest-fire/next-3-months",
    {"il": "Antalya", "start_year": 2026, "start_month": 6, "model_mode": "real"},
    expected_status=200
)

if wildfire_data:
    print("\nWildfire result details:")
    if "results" in wildfire_data and len(wildfire_data["results"]) > 0:
        first = wildfire_data["results"][0]
        print(f"  First month probability: {first.get('wildfire_probability')}")
        print(f"  First month risk score: {first.get('wildfire_risk_score')}")
        print(f"  Feature count: {first.get('feature_count')}")
        print(f"  Is real model: {wildfire_data.get('is_real_model_output')}")
        print(f"  Prediction persisted: {wildfire_data.get('prediction_persisted')}")
        
        # Check expectations
        prob = first.get('wildfire_probability', 0)
        if abs(prob - 0.55359818) < 0.001:
            print(f"  [OK] Probability matches expected (~0.554)")
            tests_passed += 1
        else:
            print(f"  [FAIL] Probability mismatch (expected ~0.554, got {prob})")
            tests_failed += 1

# Test 4: Wildfire map
map_data = test_endpoint(
    "Wildfire Map (2026/6 Real)",
    "POST",
    "/predict/forest-fire/map",
    {"year": 2026, "month": 6, "model_mode": "real", "include_unavailable": False},
    expected_status=200,
    timeout_seconds=30
)

if map_data:
    print("\nMap result details:")
    point_count = len(map_data.get("points", []))
    print(f"  Point count: {point_count}")
    if point_count > 0:
        print(f"  [OK] Map points present")

# Test 5: Combined/integrated
combined_data = test_endpoint(
    "Combined Risk (Antalya 2026/6 Real)",
    "POST",
    "/predict/combined",
    {"province": "Antalya", "basin": "Antalya Havzası", "year": 2026, "month": 6, "model_mode": "real"},
    expected_status=200,
    timeout_seconds=30
)

if combined_data:
    print("\nCombined result details:")
    print(f"  Has drought section: {'drought' in combined_data}")
    print(f"  Has wildfire section: {'wildfire' in combined_data}")
    print(f"  Has integrated section: {'integrated' in combined_data}")
    if "wildfire" in combined_data:
        wf = combined_data["wildfire"]
        print(f"  Wildfire probability: {wf.get('wildfire_probability')}")
        print(f"  Wildfire risk score: {wf.get('wildfire_risk_score')}")
        print(f"  Feature count: {wf.get('feature_count')}")
    if "integrated" in combined_data:
        integ = combined_data["integrated"]
        print(f"  Integrated risk score: {integ.get('integrated_risk_score')}")
        print(f"  Is trained model: {integ.get('is_trained_integrated_model')}")

# Test 6: Report generation
report_data = test_endpoint(
    "Report Generation (Antalya 2026/6 Real)",
    "POST",
    "/report/generate",
    {"province": "Antalya", "basin": "Antalya Havzası", "year": 2026, "month": 6, "model_mode": "real", "report_format": "decision_support"},
    expected_status=200,
    timeout_seconds=30
)

if report_data:
    print("\nReport result details:")
    print(f"  Is mock report: {report_data.get('is_mock_report')}")
    print(f"  Source: {report_data.get('source')}")
    print(f"  Prediction persisted: {report_data.get('prediction_persisted')}")
    sections = report_data.get("sections", [])
    print(f"  Section count: {len(sections)}")
    if "markdown" in report_data:
        print(f"  [OK] Markdown present ({len(report_data['markdown'])} chars)")
    if "plain_text" in report_data:
        print(f"  [OK] Plain text present ({len(report_data['plain_text'])} chars)")

print("\n" + "="*60)
print(f"SUMMARY: {tests_passed} passed, {tests_failed} failed")
print("="*60)

sys.exit(0 if tests_failed == 0 else 1)
