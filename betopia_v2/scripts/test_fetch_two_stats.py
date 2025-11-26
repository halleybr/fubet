import os
import json
import time
import requests
from pathlib import Path

BASE = Path("footy_oracle_v2")

API_KEY = os.getenv("API_FOOTBALL_KEY") or "PASTE_YOUR_KEY_HERE"

BASE_URL = "https://v3.football.api-sports.io"

TEST_FIXTURES = [
    {"fixture_id": 1202952, "league": "poland", "season": "2024"},
    {"fixture_id": 1202958, "league": "poland", "season": "2024"},
]

HEADERS = {"x-apisports-key": API_KEY}

for item in TEST_FIXTURES:
    fx_id = item["fixture_id"]
    league = item["league"]
    season = item["season"]

    out_dir = BASE / "raw" / "stats" / league / season
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{fx_id}.json"

    print(f"Requesting stats for {fx_id} ({league} {season})...")

    url = f"{BASE_URL}/fixtures/statistics"
    params = {"fixture": fx_id}

    resp = requests.get(url, headers=HEADERS, params=params, timeout=20)
    try:
        data = resp.json()
    except Exception as e:
        print(f"❌ JSON error for fixture {fx_id}: {e}")
        continue

    print(f"  → API results: {data.get('results')}")

    out_file.write_text(json.dumps(data, indent=2))

    print(f"  → Saved to {out_file}\n")

    time.sleep(1)

print("DONE: fetched test stats for 2 fixtures.")

