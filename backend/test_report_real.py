#!/usr/bin/env python
import requests
import json

base_url = "http://127.0.0.1:8000"

print("="*60)
print("TESTING: Report with month 6 (real mode)")
print("="*60)

try:
    resp = requests.post(
        f"{base_url}/report/generate",
        json={
            "province": "Antalya",
            "basin": "Antalya Havzası",
            "year": 2026,
            "month": 6,
            "model_mode": "real",
            "report_format": "decision_support"
        },
        timeout=30
    )
    print(f"\nStatus: {resp.status_code}")
    data = resp.json()
    
    if resp.status_code == 200:
        print("✓ Report generated successfully")
        print(f"\nReport details:")
        print(f"  is_mock_report: {data.get('is_mock_report')}")
        print(f"  source: {data.get('source')}")
        print(f"  prediction_persisted: {data.get('prediction_persisted')}")
        print(f"  Has sections: {len(data.get('sections', []))} sections")
        print(f"  Has markdown: {'markdown' in data}")
        print(f"  Has plain_text: {'plain_text' in data}")
    else:
        print(f"✗ Error:\n{json.dumps(data, indent=2)}")
        
except Exception as e:
    print(f"✗ ERROR: {e}")
