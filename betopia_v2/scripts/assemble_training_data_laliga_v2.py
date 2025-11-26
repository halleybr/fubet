import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

FIXTURES_DIR = BASE_DIR / "raw" / "fixtures"
STATS_DIR = BASE_DIR / "raw" / "match_stats_full"
OUT_PATH = BASE_DIR / "data" / "laliga_training_dataset_full.csv"

TARGET_LEAGUE_ID = 140  # La Liga


def load_stats(fixture_id):
    """Load stats_XXXX.json and return home/away dicts."""
    path = STATS_DIR / f"stats_{fixture_id}.json"
    if not path.exists():
        return None, None

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    response = data.get("response", [])
    if len(response) != 2:
        return None, None

    return response[0], response[1]


def extract_team_stats(stat_block):
    """Extract stats from 1 team block."""
    stats = {item["type"]: item.get("value") for item in stat_block.get("statistics", [])}

    def get_val(key):
        return stats.get(key)

    def get_pct(key):
        val = stats.get(key)
        if isinstance(val, str) and val.endswith("%"):
            return float(val.replace("%", ""))
        return val

    return {
        "shots_on_goal": get_val("Shots on Goal"),
        "shots_off_goal": get_val("Shots off Goal"),
        "total_shots": get_val("Total Shots"),
        "blocked_shots": get_val("Blocked Shots"),
        "shots_inside_box": get_val("Shots insidebox"),
        "shots_outside_box": get_val("Shots outsidebox"),
        "fouls": get_val("Fouls"),
        "corners": get_val("Corner Kicks"),
        "offsides": get_val("Offsides"),
        "possession": get_pct("Ball Possession"),
        "yellow_cards": get_val("Yellow Cards"),
        "red_cards": get_val("Red Cards"),
    }


def main():
    rows = []

    print("=== Building La Liga dataset ===")

    # Load ALL fixture files
    fixture_files = list(FIXTURES_DIR.glob("fixtures_*.json"))
    print(f"Found {len(fixture_files)} fixture files")

    for ffile in fixture_files:
        with open(ffile, "r", encoding="utf-8") as f:
            fixtures = json.load(f)

        for game in fixtures.get("response", []):
            league = game.get("league", {})
            if league.get("id") != TARGET_LEAGUE_ID:
                continue

            fixture = game.get("fixture", {})
            teams = game.get("teams", {})
            goals = game.get("goals", {})

            fixture_id = fixture.get("id")
            home_id = teams.get("home", {}).get("id")
            away_id = teams.get("away", {}).get("id")

            home_goals = goals.get("home")
            away_goals = goals.get("away")

            # Load statistics for this match
            home_block, away_block = load_stats(fixture_id)
            if not home_block or not away_block:
                continue

            # Identify which block corresponds to home
            if home_block["team"]["id"] == home_id:
                home_stats = extract_team_stats(home_block)
                away_stats = extract_team_stats(away_block)
            else:
                home_stats = extract_team_stats(away_block)
                away_stats = extract_team_stats(home_block)

            row = {
                "fixture_id": fixture_id,
                "league_id": league.get("id"),
                "season": league.get("season"),
                "round": league.get("round"),
                "date": fixture.get("date"),
                "home_team": teams.get("home", {}).get("name"),
                "away_team": teams.get("away", {}).get("name"),
                "home_goals": home_goals,
                "away_goals": away_goals,
                "total_goals": (home_goals or 0) + (away_goals or 0),
                "btts": int((home_goals or 0) > 0 and (away_goals or 0) > 0),
                "over25": int(((home_goals or 0) + (away_goals or 0)) > 2),
            }

            # Merge stats
            for k, v in home_stats.items():
                row[f"home_{k}"] = v
            for k, v in away_stats.items():
                row[f"away_{k}"] = v

            rows.append(row)

    df = pd.DataFrame(rows)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False)

    print(f"Saved {len(df)} La Liga rows")
    print("=== DONE ===")


if __name__ == "__main__":
    main()

