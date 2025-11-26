"""
assemble_training_data_v2.py

Builds a clean training dataset from:
- fixtures_39_2023.json
- match_stats_safe/*.json

SAFE MODE: Uses only downloaded 80 stats files.
"""

import os
import json
import pandas as pd
from pathlib import Path

RAW_DIR = Path("footy_oracle_v2/raw")
FIXTURE_FILE = RAW_DIR / "fixtures_39_2023.json"
STATS_DIR = RAW_DIR / "match_stats_safe"

OUTPUT_DIR = Path("footy_oracle_v2/data")
OUTPUT_DIR.mkdir(exist_ok=True)
OUTFILE = OUTPUT_DIR / "training_sample_epl_2023_80.csv"


def extract_stat(stats_list, stat_name):
    """Helper: find a statistic by its 'type' field."""
    for entry in stats_list:
        if entry.get("type") == stat_name:
            val = entry.get("value")
            if val is None:
                return 0
            if isinstance(val, str) and "%" in val:
                return float(val.replace("%", ""))  # convert "55%"  55.0
            return val
    return 0


def main():
    print("=== footy_oracle V2  Building Training Dataset (80 matches) ===")

    if not FIXTURE_FILE.exists():
        raise FileNotFoundError(" Missing fixtures file")

    with open(FIXTURE_FILE, "r") as f:
        fix_data = json.load(f)

    fixtures = fix_data.get("response", [])
    fixture_map = {fx["fixture"]["id"]: fx for fx in fixtures}

    rows = []

    for stats_file in STATS_DIR.glob("stats_*.json"):
        with open(stats_file, "r") as f:
            stats_data = json.load(f)

        # stats_data["response"] = [ {team1 stats}, {team2 stats} ]
        teams_stats = stats_data.get("response", [])
        if len(teams_stats) != 2:
            print(f" Invalid stats in {stats_file.name}, skipping.")
            continue

        # fixture id from filename
        fixture_id = int(stats_file.stem.split("_")[1])

        if fixture_id not in fixture_map:
            print(f" Fixture {fixture_id} not in fixtures list.")
            continue

        fx = fixture_map[fixture_id]

        # Teams
        home_team = fx["teams"]["home"]["name"]
        away_team = fx["teams"]["away"]["name"]

        # Goals
        goals_home = fx["goals"]["home"]
        goals_away = fx["goals"]["away"]

        # Label examples
        over25 = 1 if (goals_home + goals_away) > 2.5 else 0
        btts = 1 if (goals_home > 0 and goals_away > 0) else 0

        # Extract stats
        home_stats = teams_stats[0]["statistics"]
        away_stats = teams_stats[1]["statistics"]

        row = {
            "fixture_id": fixture_id,
            "home_team": home_team,
            "away_team": away_team,
            "goals_home": goals_home,
            "goals_away": goals_away,
            "btts": btts,
            "over25": over25,
            "home_corners": extract_stat(home_stats, "Corner Kicks"),
            "away_corners": extract_stat(away_stats, "Corner Kicks"),
            "home_yellow": extract_stat(home_stats, "Yellow Cards"),
            "away_yellow": extract_stat(away_stats, "Yellow Cards"),
            "home_red": extract_stat(home_stats, "Red Cards"),
            "away_red": extract_stat(away_stats, "Red Cards"),
            "home_shots": extract_stat(home_stats, "Shots Total"),
            "away_shots": extract_stat(away_stats, "Shots Total"),
            "home_shots_on": extract_stat(home_stats, "Shots on Goal"),
            "away_shots_on": extract_stat(away_stats, "Shots on Goal"),
            "home_possession": extract_stat(home_stats, "Ball Possession"),
            "away_possession": extract_stat(away_stats, "Ball Possession"),
            "home_danger": extract_stat(home_stats, "Attacks Dangerous"),
            "away_danger": extract_stat(away_stats, "Attacks Dangerous"),
        }

        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(OUTFILE, index=False)

    print(f"\n Dataset built: {OUTFILE}")
    print(f"Rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")


if __name__ == "__main__":
    main()

