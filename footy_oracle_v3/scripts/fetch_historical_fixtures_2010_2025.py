import os
import time
import json
from pathlib import Path
from datetime import datetime
import requests

# -----------------------------
# CONFIG
# -----------------------------

API_KEY = os.getenv("API_FOOTBALL_KEY")
if not API_KEY:
    raise RuntimeError("API_FOOTBALL_KEY is not set in environment.")

# Your existing "top leagues" list we saw in logs:
# [39, 140, 135, 78, 61, 71, 94, 203, 207, 253, 218, 250, 179, 188, 103, 235, 151, 262, 195, 226]
LEAGUE_IDS = [
    39, 140, 135, 78, 61, 71, 94, 203, 207, 253,
    218, 250, 179, 188, 103, 235, 151, 262, 195, 226,
]

START_SEASON = 2010
END_SEASON = 2025  # safe upper bound, script will just return empty for future seasons

BASE_URL = "https://v3.football.api-sports.io"

# Store fixtures inside the ML repo
BASE_DIR = Path(__file__).resolve().parents[1]  # footy_oracle_v3
RAW_FIXTURES_DIR = BASE_DIR / "raw" / "fixtures_2010_2025"
RAW_FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

INDEX_PATH = RAW_FIXTURES_DIR / "fixtures_index_2010_2025.csv"
LOG_PATH = RAW_FIXTURES_DIR / "fixtures_download.log"

HEADERS = {
    "x-apisports-key": API_KEY,
}


def log(msg: str) -> None:
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get_fixtures_for_league_season(league_id: int, season: int):
    """
    Fetch all fixtures for a given league + season with pagination.
    Returns a list of fixture objects.
    """
    fixtures = []
    page = 1
    while True:
        params = {
            "league": league_id,
            "season": season,
            "page": page,
        }
        log(f"[REQUEST] league={league_id}, season={season}, page={page}")
        resp = requests.get(f"{BASE_URL}/fixtures", headers=HEADERS, params=params, timeout=30)
        if resp.status_code == 429:
            # Rate limit – back off and retry
            log("[WARN] 429 rate limit – sleeping 60 seconds")
            time.sleep(60)
            continue
        if not resp.ok:
            log(f"[ERROR] HTTP {resp.status_code} for league={league_id}, season={season}, page={page}: {resp.text[:300]}")
            break

        data = resp.json()
        response_items = data.get("response", [])
        paging = data.get("paging", {})

        if not response_items:
            # No more fixtures
            break

        fixtures.extend(response_items)

        current_page = paging.get("current", page)
        total_pages = paging.get("total", page)
        if current_page >= total_pages:
            break

        page += 1
        # small sleep to be nice to the API
        time.sleep(1)

    return fixtures


def append_to_index(league_id: int, season: int, fixtures: list):
    """
    Append basic info about fixtures to the CSV index.
    """
    import csv

    # If index doesn't exist, write header
    exists = INDEX_PATH.exists()
    with INDEX_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow([
                "league_id",
                "season",
                "fixture_id",
                "date",
                "status_short",
                "home_team_id",
                "home_team_name",
                "away_team_id",
                "away_team_name",
            ])

        for item in fixtures:
            fixture = item.get("fixture", {})
            teams = item.get("teams", {})
            home = teams.get("home", {}) or {}
            away = teams.get("away", {}) or {}

            writer.writerow([
                league_id,
                season,
                fixture.get("id"),
                fixture.get("date"),
                fixture.get("status", {}).get("short"),
                home.get("id"),
                home.get("name"),
                away.get("id"),
                away.get("name"),
            ])


def main():
    log("=== STARTING HISTORICAL FIXTURE DOWNLOAD (2010–2025) ===")
    log(f"Raw fixtures dir: {RAW_FIXTURES_DIR}")

    for league_id in LEAGUE_IDS:
        for season in range(START_SEASON, END_SEASON + 1):
            out_dir = RAW_FIXTURES_DIR / str(league_id)
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / f"{season}.json"

            if out_file.exists():
                log(f"[SKIP] league={league_id}, season={season} already downloaded.")
                continue

            log(f"[START] league={league_id}, season={season}")
            try:
                fixtures = get_fixtures_for_league_season(league_id, season)
            except Exception as e:
                log(f"[ERROR] Exception for league={league_id}, season={season}: {e}")
                # brief backoff before next league/season
                time.sleep(5)
                continue

            if not fixtures:
                log(f"[INFO] No fixtures returned for league={league_id}, season={season}. Saving empty list.")
                out_file.write_text("[]", encoding="utf-8")
            else:
                with out_file.open("w", encoding="utf-8") as f:
                    json.dump(fixtures, f)

                log(f"[OK] league={league_id}, season={season} fixtures={len(fixtures)}")

                # Update index with basic fixture info
                append_to_index(league_id, season, fixtures)

            # polite delay between league/season combos
            time.sleep(1)

    log("=== COMPLETED HISTORICAL FIXTURE DOWNLOAD (2010–2025) ===")


if __name__ == "__main__":
    main()
