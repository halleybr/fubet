"""
Fetch full match statistics for ALL extra European leagues (Tier 2)
This reads fixture files from footy_oracle_v2/raw/fixtures and downloads
stats for each fixture_id.

Stats saved to:
footy_oracle_v2/raw/match_stats_full/stats_<fixture_id>.json
"""

import os
import json
import time
import requests
from pathlib import Path

API_KEY = os.getenv("FOOTBALL_API_KEY")
BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}

FIXTURE_DIR = Path("footy_oracle_v2/raw/fixtures")
OUTPUT_DIR = Path("footy_oracle_v2/raw/match_stats_full")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_stats(fixture_id):
    """Download full stats for a single fixture."""
    url = f"{BASE_URL}/fixtures/statistics?fixture={fixture_id}"
    print(f"    Fetching stats for fixture {fixture_id}")

    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"    Failed stats for {fixture_id}: HTTP {response.status_code}")
        return False

    filepath = OUTPUT_DIR / f"stats_{fixture_id}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(response.text)

    print(f"    Saved stats  {filepath}")
    return True


def process_fixture_file(file_path):
    """Extract fixture IDs from one league-season file."""
    print(f"\n=== Processing {file_path.name} ===")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    fixtures = data.get("response", [])
    print(f"   Found {len(fixtures)} fixtures")

    for fxt in fixtures:
        fixture = fxt.get("fixture", {})
        fixture_id = fixture.get("id")
        if not fixture_id:
            print("    Missing fixture ID  skipping")
            continue

        fetch_stats(fixture_id)
        time.sleep(1.2)  # avoid rate limits


def main():
    print("=== EXTRA LEAGUES  FULL MATCH STATS DOWNLOADER ===\n")

    fixture_files = list(FIXTURE_DIR.glob("fixtures_*.json"))
    print(f"Found {len(fixture_files)} fixture files to process\n")

    for file_path in fixture_files:
        process_fixture_file(file_path)

    print("\n=== DONE: Extra leagues full statistics downloaded ===")


if __name__ == "__main__":
    main()

