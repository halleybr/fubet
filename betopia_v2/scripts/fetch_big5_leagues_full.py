"""
footy_oracle V2 - BIG 5 LEAGUES Full Stats Ingestion
Runs unattended for EPL, La Liga, Serie A, Bundesliga, Ligue 1

League IDs:
  39  = EPL
  140 = La Liga
  135 = Serie A
  78  = Bundesliga
  61  = Ligue 1

Seasons:
  2021, 2022, 2023, 2024

Outputs:
  footy_oracle_v2/raw/match_stats_full/stats_<fixture_id>.json
"""

import os
import time
import json
from pathlib import Path
import requests

API_BASE = "https://v3.football.api-sports.io"
API_KEY = os.getenv("API_FOOTBALL_KEY")

if not API_KEY:
    raise RuntimeError("API_FOOTBALL_KEY is not set")

HEADERS = {"x-apisports-key": API_KEY}

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "raw"
STATS_DIR = RAW_DIR / "match_stats_full"
STATS_DIR.mkdir(exist_ok=True)

LEAGUES = {
    39: "EPL",
    140: "LaLiga",
    135: "SerieA",
    78: "Bundesliga",
    61: "Ligue1"
}

SEASONS = [2021, 2022, 2023, 2024]

SLEEP = 0.25
MAX_CALLS = 50000


def http_get(endpoint, params):
    url = f"{API_BASE}{endpoint}"
    r = requests.get(url, headers=HEADERS, params=params, timeout=15)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    return r.json()


def download_fixtures(league, season):
    path = RAW_DIR / f"fixtures_{league}_{season}.json"
    if path.exists():
        return path

    data = http_get("/fixtures", {"league": league, "season": season})
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def load_fixture_ids(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    fixture_ids = []
    for f in raw.get("response", []):
        fid = f.get("fixture", {}).get("id")
        if fid:
            fixture_ids.append(fid)
    return fixture_ids


def download_stats(fixture_id):
    out = STATS_DIR / f"stats_{fixture_id}.json"
    if out.exists():
        return False

    data = http_get("/fixtures/statistics", {"fixture": fixture_id})
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return True


def main():
    total_new = 0
    total_calls = 0

    print("=== footy_oracle V2  BIG 5 LEAGUES Ingestion ===")

    for league_id, name in LEAGUES.items():
        print(f"\n===== League {league_id} ({name}) =====")

        for season in SEASONS:
            if total_calls >= MAX_CALLS:
                print("Hit max call limit, stop and resume later.")
                return

            print(f"\n--- Season {season} ---")

            fixtures_path = download_fixtures(league_id, season)
            total_calls += 1

            fixture_ids = load_fixture_ids(fixtures_path)
            print(f"Found {len(fixture_ids)} fixtures")

            for i, fid in enumerate(fixture_ids, start=1):
                if total_calls >= MAX_CALLS:
                    print("Reached MAX_CALLS safety limit.")
                    return

                try:
                    saved = download_stats(fid)
                    if saved:
                        total_new += 1
                        total_calls += 1

                        if total_new % 50 == 0:
                            print(f"Saved {total_new} stats so far...")

                    time.sleep(SLEEP)

                except Exception as e:
                    print(f" Error fixture {fid}: {e}")
                    continue

    print("\n=== DONE ===")
    print(f"Total new stats: {total_new}")
    print(f"Total API calls: {total_calls}")


if __name__ == "__main__":
    main()

