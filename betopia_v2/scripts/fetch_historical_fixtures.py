"""
fetch_historical_fixtures.py

Downloads historical fixtures for footy_oracle V2 training.
SAFE MODE: Only fetches ONE season today to stay within 100 requests.
"""

import os
import json
import requests

# Load API key from environment variable
API_KEY = os.environ.get("API_FOOTBALL_KEY")

if not API_KEY:
    raise Exception("❌ Missing API_FOOTBALL_KEY. Set it with: setx API_FOOTBALL_KEY \"your_key_here\"")

BASE_URL = "https://v3.football.api-sports.io/"

HEADERS = {
    "x-rapidapi-key": API_KEY,
    "x-rapidapi-host": "v3.football.api-sports.io"
}


# SAFE MODE: Only fetch ONE season today to save API calls
LEAGUES = {
    39: ["2023"]  # Premier League 2023 season only (1 request)
}

OUTPUT_DIR = "footy_oracle_v2/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_fixtures(league_id, season):
    """Fetch fixtures for a single league + season."""
    url = f"{BASE_URL}fixtures?league={league_id}&season={season}"
    print(f"Fetching fixtures: League {league_id} Season {season}")

    r = requests.get(url, headers=HEADERS)
    data = r.json()

    filepath = f"{OUTPUT_DIR}/fixtures_{league_id}_{season}.json"

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"✅ Saved {filepath}")


def main():
    print("=== footy_oracle V2 🔄 Fetching Historical Fixtures (SAFE MODE) ===")

    for league_id, seasons in LEAGUES.items():
        for season in seasons:
            fetch_fixtures(league_id, season)

    print("\n✅ DONE! 1 fixture file downloaded safely.")


if __name__ == "__main__":
    main()
