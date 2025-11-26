"""
Fetch fixtures for extra European leagues (Tier 2 set)
Seasons: 20212024
Matches Big-5 storage layout
"""

import os
import requests
import time
from pathlib import Path

API_KEY = os.getenv("FOOTBALL_API_KEY")
BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}

# Tier 2 European Leagues (after Big-5)
LEAGUES = {
    "belgium": 144,
    "netherlands": 88,
    "portugal": 94,
    "turkey": 203,
    "scotland": 179,
    "austria": 218,
    "switzerland": 207,
    "denmark": 103,
    "norway": 103,       # Eliteserien
    "sweden": 113,
    "poland": 106,
    "croatia": 184,
    "czech": 344,
    "greece": 197,
}

SEASONS = [2021, 2022, 2023, 2024]

OUTPUT_DIR = Path("footy_oracle_v2/raw/fixtures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_fixtures(league_name, league_id, season):
    """Fetch fixtures for a given league + season"""
    url = f"{BASE_URL}/fixtures?league={league_id}&season={season}"

    print(f"=== Fetching {league_name} {season} ===")

    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f" Failed to fetch {league_name} {season}: {response.status_code}")
        return

    data = response.json()

    filepath = OUTPUT_DIR / f"fixtures_{league_name}_{season}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(response.text)

    print(f" Saved  {filepath}")


def main():
    print("=== EXTRA LEAGUES FIXTURE FETCHER ===\n")

    for league_name, league_id in LEAGUES.items():
        for season in SEASONS:
            fetch_fixtures(league_name, league_id, season)
            time.sleep(1.2)  # rate limit protection

    print("\n=== DONE: Extra leagues fixtures downloaded ===")


if __name__ == "__main__":
    main()

