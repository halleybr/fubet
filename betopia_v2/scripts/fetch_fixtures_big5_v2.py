import os
import json
import time
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = BASE_DIR / "raw" / "fixtures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

API_KEY = os.getenv("API_FOOTBALL_KEY")
HEADERS = {
    "x-apisports-key": API_KEY,
    "x-rapidapi-host": "v3.football.api-sports.io"
}

LEAGUES = {
    39: "epl",
    140: "laliga",
    135: "seriea",
    78: "bundesliga",
    61: "ligue1",
}

SEASONS = [2021, 2022, 2023, 2024]


def fetch_fixtures(league_id, season):
    url = f"https://v3.football.api-sports.io/fixtures?league={league_id}&season={season}"
    r = requests.get(url, headers=HEADERS)

    if r.status_code != 200:
        print(f" Error fetching {league_id} {season}: {r.status_code}")
        return None

    return r.json()


def main():
    print("=== Fetching Big 5 Fixtures ===")

    for league_id, name in LEAGUES.items():
        for season in SEASONS:
            print(f"Fetching league {league_id} season {season}...")

            data = fetch_fixtures(league_id, season)
            if not data:
                continue

            out_file = OUT_DIR / f"fixtures_{league_id}_{season}.json"
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            print(f" Saved: {out_file}")

            time.sleep(1)

    print("=== DONE: Fixtures downloaded ===")


if __name__ == "__main__":
    main()

