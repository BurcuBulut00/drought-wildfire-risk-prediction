#!/usr/bin/env python
import requests
import json

base_url = "http://127.0.0.1:8000"

print("="*60)
print("TESTING: Month availability for Antalya 2026")
print("="*60)

# Test individual months
months_to_test = [6, 7, 8]
for month in months_to_test:
    print(f"\nTesting month {month}...")
    try:
        resp = requests.post(
            f"{base_url}/predict/forest-fire/next-3-months",
            json={"il": "Antalya", "start_year": 2026, "start_month": month, "model_mode": "mock"},
            timeout=10
        )
        print(f"  Status: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            print(f"  Returned {len(results)} results")
            for r in results:
                print(f"    - {r.get('year')}/{r.get('month')}")
        else:
            print(f"  Error: {resp.json().get('detail')}")
    except Exception as e:
        print(f"  ERROR: {e}")

# Test which single month works best with report
print("\n" + "="*60)
print("TESTING: Report with month 6 (mock mode first)")
print("="*60)

try:
    resp = requests.post(
        f"{base_url}/report/generate",
        json={"province": "Antalya", "basin": "Antalya Havzası", "year": 2026, "month": 6, "model_mode": "mock", "report_format": "decision_support"},
        timeout=15
    )
    print(f"Status: {resp.status_code}")
    data = resp.json()
    if resp.status_code == 200:
        print("✓ Report generated successfully (mock mode)")
        print(f"  Has markdown: {'markdown' in data}")
        print(f"  Has plaintext: {'plain_text' in data}")
    else:
        print(f"Error: {json.dumps(data, indent=2)}")
except Exception as e:
    print(f"ERROR: {e}")
