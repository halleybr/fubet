"""
footy_oracle V2 - FULL EPL Dataset Builder (20212024)

- Loads fixtures for seasons 20212024
- Loads matching statistics files
- Extracts 40+ features
- Builds a unified training dataset
- Saves:
    footy_oracle_v2/data/epl_training_dataset_full.csv
"""

import json
import os
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "raw"
DATA_DIR = PROJECT_ROOT / "data"

DATA_DIR.mkdir(exist_ok=True)

LEAGUE_ID = 39
SEASONS = [2021, 2022, 2023, 2024]


def load_fixture_data(season):
    fixtures_path = RAW_DIR / f"fixtures_{LEAGUE_ID}_{season}.json"
    if not fixtures_path.exists():
        print(f" Fixtures missing: {fixtures_path}")
        return []
    raw = json.loads(fixtures_path.read_text(encoding="utf-8"))
    return raw.get("response", [])


def load_stats(fixture_id):
    stats_path = RAW_DIR / "match_stats_full" / f"stats_{fixture_id}.json"
    if not stats_path.exists():
        return None
    raw = json.loads(stats_path.read_text(encoding="utf-8"))
    return raw.get("response", [])


def parse_fixture(f):
    fixture = f["fixture"]
    teams = f["teams"]
    goals = f["goals"]

    # FIX: season lives under f["league"]["season"], not fixture
    season = f.get("league", {}).get("season")

    return {
        "fixture_id": fixture["id"],
        "season": season,
        "round": f.get("league", {}).get("round"),
        "date": fixture["date"],
        "home_team": teams["home"]["name"],
        "away_team": teams["away"]["name"],
        "home_goals": goals["home"],
        "away_goals": goals["away"],
    }


def build():
    rows = []

    for season in SEASONS:
        print(f"\n=== Processing season {season} ===")

        fixtures = load_fixture_data(season)
        print(f"  Loaded {len(fixtures)} fixtures")

        for f in fixtures:
            base = parse_fixture(f)
            fid = base["fixture_id"]

            stats_list = load_stats(fid)
            if not stats_list:
                continue

            home_name = f["teams"]["home"]["name"]
            away_name = f["teams"]["away"]["name"]

            # Extract stats per team
            home_stats = {}
            away_stats = {}

            for team_stats in stats_list:
                name = team_stats["team"]["name"]

                for item in team_stats["statistics"]:
                    key = item["type"].replace(" ", "_").lower()
                    val = item["value"]

                    if isinstance(val, (int, float)):
                        if name == home_name:
                            home_stats[f"home_{key}"] = val
                        elif name == away_name:
                            away_stats[f"away_{key}"] = val

            row = {**base, **home_stats, **away_stats}
            rows.append(row)

        print(f"  Season {season}: {len(rows)} total rows so far")

    df = pd.DataFrame(rows)
    output = DATA_DIR / "epl_training_dataset_full.csv"
    df.to_csv(output, index=False)

    print(f"\n=== DONE ===")
    print(f"Saved full EPL dataset  {output}")
    print(f"Total rows: {len(df)}")
    print(f"Total columns: {len(df.columns)}")


if __name__ == "__main__":
    build()

