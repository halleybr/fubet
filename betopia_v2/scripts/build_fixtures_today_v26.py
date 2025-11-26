# STATUS: PATCHED — FULL LIVE FIXTURE FETCHER FOR V2.6
# Replaces historical CSV filtering with real API-Football daily fixtures.

import requests
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone

# ---------------------------------------------------------
# CONFIG
# ---------------------------------------------------------
API_KEY = "630aac264ef27676e498d4f4edc212e0"
BASE_URL = "https://v3.football.api-sports.io"

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "derived" / "predictions" / "fixtures_today.csv"

HEADERS = {
    "x-apisports-key": API_KEY,
    "x-apisports-host": "v3.football.api-sports.io"
}

# ---------------------------------------------------------
# FETCH TODAY'S FIXTURES
# ---------------------------------------------------------
def fetch_fixtures_for_today():
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    url = f"{BASE_URL}/fixtures"
    params = {"date": today_str}

    print("Fetching fixtures for:", today_str)
    r = requests.get(url, headers=HEADERS, params=params)
    
    if r.status_code != 200:
        raise RuntimeError(f"❌ API Error {r.status_code}: {r.text}")

    data = r.json().get("response", [])
    print("Fetched fixtures:", len(data))

    rows = []
    for item in data:
        fixture = item.get("fixture", {})
        teams = item.get("teams", {})
        league = item.get("league", {})

        rows.append({
            "fixture_id": fixture.get("id"),
            "date": fixture.get("date"),
            "home_team": teams.get("home", {}).get("name"),
            "away_team": teams.get("away", {}).get("name"),
            "home_id": teams.get("home", {}).get("id"),
            "away_id": teams.get("away", {}).get("id"),
            "league_id": league.get("id"),
            "league_name": league.get("name"),
            "season": league.get("season"),
        })

    return pd.DataFrame(rows)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------
df_today = fetch_fixtures_for_today()

if len(df_today) == 0:
    raise ValueError("❌ No fixtures returned from API-Football.")

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
df_today.to_csv(OUT_PATH, index=False)

print("Saved:", OUT_PATH, "| Rows:", len(df_today))
