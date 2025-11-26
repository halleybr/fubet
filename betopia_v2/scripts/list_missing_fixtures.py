import os
import json
from pathlib import Path
import requests

API_BASE = "https://v3.football.api-sports.io"
API_KEY = os.getenv("APIFOOTBALL_API_KEY")  # make sure this is set in your env
RAW_FIXTURES_DIR = Path(__file__).resolve().parents[1] / "raw" / "fixtures"
TODO_PATH = Path(__file__).resolve().parents[1] / "raw" / "fixtures_download_todo.json"

def load_existing_fixtures():
    RAW_FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    existing = set()
    for f in RAW_FIXTURES_DIR.glob("fixtures_*_*.json"):
        name = f.stem  # e.g. fixtures_39_2021 or fixtures_sweden_2021
        parts = name.split("_")
        # Expect either fixtures_<leagueId>_<season> OR fixtures_<name>_<season>
        if len(parts) >= 3:
            season = parts[-1]
            league_key = "_".join(parts[1:-1])
            existing.add((league_key, season))
    return existing

def fetch_all_leagues():
    headers = {
        "x-apisports-key": API_KEY
    }
    url = f"{API_BASE}/leagues"
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data.get("response", [])

def build_missing_list():
    if not API_KEY:
        raise RuntimeError("APIFOOTBALL_API_KEY not set in environment variables.")

    existing = load_existing_fixtures()
    print(f"Found {len(existing)} existing league-season fixture files.")

    leagues = fetch_all_leagues()
    print(f"Fetched {len(leagues)} leagues from API-Football.")

    missing = []

    for item in leagues:
        league = item.get("league", {})
        country = item.get("country", {})
        seasons = item.get("seasons", [])

        league_id = str(league.get("id"))
        league_name = league.get("name")
        country_name = country.get("name")

        for s in seasons:
            year = str(s.get("year"))
            # Filter: only last 4 seasons
            try:
                if int(year) < 2021:
                    continue
            except (TypeError, ValueError):
                continue

            league_key_id = league_id  # id-based key
            if (league_key_id, year) in existing:
                continue

            missing.append({
                "league_id": league_id,
                "league_name": league_name,
                "country": country_name,
                "season": year
            })

    missing_sorted = sorted(missing, key=lambda x: (x["country"] or "", x["league_name"] or "", x["season"]))

    TODO_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TODO_PATH, "w", encoding="utf-8") as f:
        json.dump(missing_sorted, f, indent=2, ensure_ascii=False)

    print(f"✅ Wrote {len(missing_sorted)} missing league-season combos to {TODO_PATH}")

if __name__ == "__main__":
    build_missing_list()
