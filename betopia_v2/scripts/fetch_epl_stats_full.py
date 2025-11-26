"""
footy_oracle V2 - Full EPL Stats Ingestion (Seasons 20212024)

- Fetches fixtures for league 39 (EPL) for seasons 20212024
- Fetches full match statistics for every fixture
- Saves:
    footy_oracle_v2/raw/fixtures_39_<season>.json
    footy_oracle_v2/raw/match_stats_full/stats_<fixture_id>.json

Safe to re-run: it skips files that already exist.
"""

import os
import time
import json
from pathlib import Path
import requests

# ----------------- CONFIG -----------------

API_BASE_URL = "https://v3.football.api-sports.io"
LEAGUE_ID = 39  # EPL
SEASONS = [2021, 2022, 2023, 2024]

# IMPORTANT: environment variable must be set
API_KEY = os.getenv("API_FOOTBALL_KEY")

if not API_KEY:
    raise RuntimeError(
        "API_FOOTBALL_KEY environment variable is not set. "
        "Please set it to your API-Football key."
    )

HEADERS = {
    "x-apisports-key": API_KEY
}

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # footy_oracle_v2/
RAW_DIR = PROJECT_ROOT / "raw"
FIXTURES_DIR = RAW_DIR
STATS_DIR = RAW_DIR / "match_stats_full"

STATS_DIR.mkdir(parents=True, exist_ok=True)

# Safety delay
SLEEP_BETWEEN_CALLS = 0.3
MAX_CALLS_PER_RUN = 20000  # huge safety ceiling


def http_get(endpoint: str, params: dict) -> dict:
    """Wrapper for GET requests with error handling."""
    url = f"{API_BASE_URL}{endpoint}"
    resp = requests.get(url, headers=HEADERS, params=params, timeout=15)

    if resp.status_code != 200:
        raise RuntimeError(
            f"HTTP {resp.status_code} for {url} | params={params} | body={resp.text[:200]}"
        )
    return resp.json()


def download_fixtures_for_season(season: int) -> Path:
    """Download fixtures for a given season if not already present."""
    fixtures_path = FIXTURES_DIR / f"fixtures_{LEAGUE_ID}_{season}.json"

    if fixtures_path.exists():
        print(f" Fixtures already exist for {season}  {fixtures_path.name}")
        return fixtures_path

    print(f"\n=== Downloading fixtures for EPL {season} (league={LEAGUE_ID}) ===")
    params = {"league": LEAGUE_ID, "season": season}

    data = http_get("/fixtures", params)
    print(f"   Received {data.get('results', 0)} fixtures")

    fixtures_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"   Saved to {fixtures_path}")
    return fixtures_path


def load_fixture_ids(fixtures_path: Path) -> list[int]:
    """Extract fixture IDs from fixtures JSON."""
    raw = json.loads(fixtures_path.read_text(encoding="utf-8"))
    fixtures = raw.get("response", [])
    fixture_ids = []

    for f in fixtures:
        fid = f.get("fixture", {}).get("id")
        if fid:
            fixture_ids.append(fid)

    print(f"   Extracted {len(fixture_ids)} fixture IDs from {fixtures_path.name}")
    return fixture_ids


def fetch_stats_for_fixture(fixture_id: int):
    """Fetch statistics for a single fixture."""
    out_path = STATS_DIR / f"stats_{fixture_id}.json"

    if out_path.exists():
        return  # skip if already downloaded

    params = {"fixture": fixture_id}
    data = http_get("/fixtures/statistics", params)

    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def main():
    print("=== footy_oracle V2  Full EPL Stats Ingestion (20212024) ===")
    total_calls = 0
    total_new_stats = 0

    for season in SEASONS:
        print(f"\n===== Season {season} =====")

        fixtures_path = download_fixtures_for_season(season)
        total_calls += 1

        fixture_ids = load_fixture_ids(fixtures_path)

        season_new = 0
        for idx, fid in enumerate(fixture_ids, start=1):
            if total_calls >= MAX_CALLS_PER_RUN:
                print("\n Safety call limit reached. Stop and re-run later.")
                return

            try:
                fetch_stats_for_fixture(fid)
                total_calls += 1
                season_new += 1

                if season_new % 25 == 0:
                    print(f"  {season_new} new stats saved ({idx}/{len(fixture_ids)})")

                time.sleep(SLEEP_BETWEEN_CALLS)

            except Exception as e:
                print(f" Error fetching stats for fixture {fid}: {e}")
                continue

        print(f" Season {season} complete. New stats fetched this run: {season_new}")
        total_new_stats += season_new

    print("\n=== DONE ===")
    print(f"Total API calls this run: {total_calls}")
    print(f"Total new stats files saved: {total_new_stats}")


if __name__ == "__main__":
    main()

