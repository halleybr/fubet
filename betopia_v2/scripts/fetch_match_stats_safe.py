"""
fetch_match_stats_safe.py

SAFE MODE: Fetch match statistics for ONLY the first 80 fixtures.
Prevents exceeding the free tier 100-requests daily limit.
"""

import os
import json
import time
import requests
from pathlib import Path

# Load API key
API_KEY = os.getenv("API_FOOTBALL_KEY")
if not API_KEY:
    raise Exception(" Missing API_FOOTBALL_KEY environment variable")

BASE_URL = "https://v3.football.api-sports.io/"

HEADERS = {
    "x-apisports-key": API_KEY,
    "x-apisports-host": "v3.football.api-sports.io"
}

RAW_DIR = Path("footy_oracle_v2/raw")
STATS_DIR = RAW_DIR / "match_stats_safe"
STATS_DIR.mkdir(exist_ok=True)

FIXTURE_FILE = RAW_DIR / "fixtures_39_2023.json"

MAX_REQUESTS = 80   # SAFE LIMIT FOR TODAY


def fetch_stats(fixture_id):
    url = f"{BASE_URL}fixtures/statistics?fixture={fixture_id}"
    r = requests.get(url, headers=HEADERS)
    return r.json()


def main():
    print("=== footy_oracle V2  Fetching Match Stats (SAFE MODE: First 80) ===")

    if not FIXTURE_FILE.exists():
        raise FileNotFoundError(f" Fixture file not found: {FIXTURE_FILE}")

    with open(FIXTURE_FILE, "r") as f:
        data = json.load(f)

    fixtures = data.get("response", [])
    total_fixtures = len(fixtures)

    print(f"Found {total_fixtures} fixtures in 2023 EPL season.")
    print("Starting safe stats download (max 80 requests)...")

    request_count = 0

    for fx in fixtures[:MAX_REQUESTS]:
        fixture_id = fx["fixture"]["id"]
        outpath = STATS_DIR / f"stats_{fixture_id}.json"

        print(f" Fetching stats for fixture {fixture_id} ({request_count+1}/{MAX_REQUESTS})")

        stats = fetch_stats(fixture_id)

        with open(outpath, "w") as f:
            json.dump(stats, f, indent=2)

        print(f"    Saved  {outpath}")

        request_count += 1
        time.sleep(1.2)  # Respect rate limits

        if request_count >= MAX_REQUESTS:
            break

    print(f"\n SAFE MODE COMPLETE  Downloaded {request_count} match stats files.")
    print("You're safely below 100 requests for today.")
    print("Tomorrow: FULL MEGA PLAN DOWNLOAD begins (all leagues, all seasons, all stats).")


if __name__ == "__main__":
    main()

