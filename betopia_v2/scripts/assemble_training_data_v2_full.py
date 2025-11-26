import os
import json
from pathlib import Path
import csv

RAW = Path(__file__).resolve().parents[1] / "raw"
FIX_DIR = RAW / "fixtures"
STAT_DIR = RAW / "stats"

OUT_PATH = Path(__file__).resolve().parents[1] / "data" / "training_data_full_v2.csv"


def safe_get(d, *keys, default=None):
    """Safely extract nested values without throwing errors."""
    for k in keys:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return default
    return d


def load_json(path):
    try:
        with open(path, "r", encoding="utf8") as f:
            return json.load(f)
    except:
        return None


def valid_goals(resp):
    """Skip fixtures with missing or invalid goal data."""
    g = resp.get("goals")
    if g is None or not isinstance(g, dict):
        return False
    if g.get("home") is None or g.get("away") is None:
        return False
    return True


def extract_stats(stats_json, fixture_id, home_team, away_team):
    """Extract home/away stats dictionaries safely."""
    home_stats = {}
    away_stats = {}

    if not stats_json or "response" not in stats_json:
        return home_stats, away_stats

    for match in stats_json["response"]:
        if match.get("fixture", {}).get("id") != fixture_id:
            continue

        stats_list = match.get("statistics", [])

        for entry in stats_list:
            tname = safe_get(entry, "team", "name")
            stats_arr = entry.get("stats", [])

            if tname == home_team:
                home_stats = {i["type"]: i["value"] for i in stats_arr if "type" in i}

            if tname == away_team:
                away_stats = {i["type"]: i["value"] for i in stats_arr if "type" in i}

    return home_stats, away_stats


def build_dataset():
    print("=== footy_oracle V2 • FULL Dataset Builder ===")

    fixture_files = list(FIX_DIR.glob("fixtures_*.json"))
    print(f"Found {len(fixture_files)} fixture files")

    rows = []

    for fx_path in fixture_files:
        fx_json = load_json(fx_path)
        if not fx_json or "response" not in fx_json:
            continue

        league_id = fx_path.stem.split("_")[1]
        season = fx_path.stem.split("_")[2]

        stat_path = STAT_DIR / f"stats_{league_id}_{season}.json"
        stats_json = load_json(stat_path)

        for resp in fx_json["response"]:
            # Skip fixtures with missing goals
            if not valid_goals(resp):
                continue

            fx = resp.get("fixture", {})
            teams = resp.get("teams", {})
            goals = resp.get("goals", {})

            fixture_id = fx.get("id")
            home_team = safe_get(teams, "home", "name")
            away_team = safe_get(teams, "away", "name")

            gh = goals.get("home")
            ga = goals.get("away")

            # Targets
            btts = 1 if (gh > 0 and ga > 0) else 0
            over25 = 1 if (gh + ga > 2) else 0

            # Extract stats
            home_stats, away_stats = extract_stats(
                stats_json, fixture_id, home_team, away_team
            )

            rows.append({
                "fixture_id": fixture_id,
                "league_id": league_id,
                "season": season,
                "home_team": home_team,
                "away_team": away_team,
                "goals_home": gh,
                "goals_away": ga,
                "btts": btts,
                "over25": over25,
                "home_shots": home_stats.get("Shots on Goal", 0),
                "away_shots": away_stats.get("Shots on Goal", 0),
                "home_total_shots": home_stats.get("Total Shots", 0),
                "away_total_shots": away_stats.get("Total Shots", 0),
                "home_corners": home_stats.get("Corner Kicks", 0),
                "away_corners": away_stats.get("Corner Kicks", 0),
                "home_yellow": home_stats.get("Yellow Cards", 0),
                "away_yellow": away_stats.get("Yellow Cards", 0),
                "home_red": home_stats.get("Red Cards", 0),
                "away_red": away_stats.get("Red Cards", 0),
                "home_possession": home_stats.get("Ball Possession", 0),
                "away_possession": away_stats.get("Ball Possession", 0),
                "home_danger": home_stats.get("Dangerous Attacks", 0),
                "away_danger": away_stats.get("Dangerous Attacks", 0),
            })

    # Write CSV
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Dataset built: {OUT_PATH}")
    print(f"Rows: {len(rows)}")


if __name__ == "__main__":
    build_dataset()
