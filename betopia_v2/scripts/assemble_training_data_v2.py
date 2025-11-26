"""
assemble_training_data_v2.py  (REAL V2 BUILDER — FIXED)

Builds footy_oracle V2 training datasets from GLOBAL raw downloads.

Fixes included:
- Supports BOTH fixture JSON formats:
    1) {"response": [...]}
    2) [...]
- Safe loading of all fixture files
- Safe loading of all stats files
- Full global V2 builder
"""

import json
from pathlib import Path
import pandas as pd

RAW_DIR = Path("footy_oracle_v2/raw")
OUT_DIR = Path("footy_oracle_v2/data")
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def find_json_files(root: Path, patterns):
    files = []
    for pat in patterns:
        files.extend(root.rglob(pat))
    return sorted(set(files))


def safe_int(x, default=0):
    try:
        if x is None:
            return default
        return int(x)
    except Exception:
        return default


def safe_float(x, default=0.0):
    try:
        if x is None:
            return default
        if isinstance(x, str) and "%" in x:
            return float(x.replace("%", ""))
        return float(x)
    except Exception:
        return default


def extract_stat(stats_list, stat_name):
    if not isinstance(stats_list, list):
        return 0
    for entry in stats_list:
        if entry.get("type") == stat_name:
            return safe_float(entry.get("value"), 0)
    return 0


# ---------------------------------------------------------
# FIX: Flexible fixture loading (dict OR list format)
# ---------------------------------------------------------
def load_all_fixtures():
    fixture_files = find_json_files(RAW_DIR, ["fixtures*.json", "*fixtures*.json"])
    if not fixture_files:
        raise FileNotFoundError(f"No fixture JSON files found in {RAW_DIR}")

    all_rows = []

    for fp in fixture_files:
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            print(f"⚠️ Could not parse fixture file: {fp}")
            continue

        # FIX: Support both formats
        if isinstance(raw, dict) and "response" in raw:
            fixtures = raw["response"]
        elif isinstance(raw, list):
            fixtures = raw
        else:
            print(f"⚠️ Invalid fixture file format: {fp}")
            continue

        for fx in fixtures:
            try:
                fixture_id = fx["fixture"]["id"]
                date = fx["fixture"]["date"]
                league_id = fx["league"]["id"]
                season = fx["league"].get("season")
                home_id = fx["teams"]["home"]["id"]
                away_id = fx["teams"]["away"]["id"]
                home_name = fx["teams"]["home"]["name"]
                away_name = fx["teams"]["away"]["name"]
                goals_home = safe_int(fx["goals"]["home"], 0)
                goals_away = safe_int(fx["goals"]["away"], 0)
            except Exception:
                continue

            all_rows.append({
                "fixture_id": fixture_id,
                "date": date,
                "league_id": league_id,
                "season": season,
                "home_id": home_id,
                "away_id": away_id,
                "home_team": home_name,
                "away_team": away_name,
                "goals_home": goals_home,
                "goals_away": goals_away,
            })

    df = pd.DataFrame(all_rows)
    if df.empty:
        raise ValueError("Fixtures dataframe is empty after loading all files.")

    df["date"] = pd.to_datetime(df["date"], errors="coerce", utc=True)
    df = df.dropna(subset=["date"])
    return df


# ---------------------------------------------------------
# Stats loader
# ---------------------------------------------------------
def load_all_stats():
    stats_files = find_json_files(RAW_DIR, ["stats_*.json", "*stats*.json", "match_stats*.json"])
    rows = []

    for fp in stats_files:
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            print(f"⚠️ Could not parse stats file: {fp}")
            continue

        resp = raw.get("response", [])
        if len(resp) != 2:
            continue

        # Fixture ID detection
        fixture_id = None
        stem = fp.stem
        if "stats_" in stem:
            try:
                fixture_id = int(stem.split("_")[1])
            except Exception:
                fixture_id = None

        if fixture_id is None:
            try:
                fixture_id = resp[0]["fixture"]["id"]
            except Exception:
                continue

        try:
            home_stats = resp[0]["statistics"]
            away_stats = resp[1]["statistics"]
        except Exception:
            continue

        rows.append({
            "fixture_id": fixture_id,
            "home_corners": extract_stat(home_stats, "Corner Kicks"),
            "away_corners": extract_stat(away_stats, "Corner Kicks"),
            "home_yellow": extract_stat(home_stats, "Yellow Cards"),
            "away_yellow": extract_stat(away_stats, "Yellow Cards"),
            "home_red": extract_stat(home_stats, "Red Cards"),
            "away_red": extract_stat(away_stats, "Red Cards"),
        })

    return pd.DataFrame(rows).drop_duplicates("fixture_id")


# ---------------------------------------------------------
# Rolling feature builder
# ---------------------------------------------------------
def add_team_rolling_features(matches: pd.DataFrame):
    base = matches.copy()
    base["total_goals"] = base["goals_home"] + base["goals_away"]
    base["btts"] = ((base["goals_home"] > 0) & (base["goals_away"] > 0)).astype(int)
    base["over25"] = (base["total_goals"] > 2.5).astype(int)

    base["home_corners"] = base.get("home_corners", 0).fillna(0)
    base["away_corners"] = base.get("away_corners", 0).fillna(0)
    base["total_corners"] = base["home_corners"] + base["away_corners"]

    base["home_cards"] = base.get("home_yellow", 0).fillna(0) + base.get("home_red", 0).fillna(0)
    base["away_cards"] = base.get("away_yellow", 0).fillna(0) + base.get("away_red", 0).fillna(0)
    base["total_cards"] = base["home_cards"] + base["away_cards"]

    # Build long table
    home_long = base[[
        "fixture_id", "date", "league_id", "season",
        "home_id", "home_team", "goals_home", "goals_away",
        "home_corners", "away_corners", "home_cards", "away_cards",
        "btts", "over25", "total_goals", "total_corners", "total_cards"
    ]].copy()

    home_long.rename(columns={
        "home_id": "team_id", "home_team": "team_name",
        "goals_home": "gf", "goals_away": "ga",
        "home_corners": "cf", "away_corners": "ca",
        "home_cards": "cards_f", "away_cards": "cards_a"
    }, inplace=True)

    home_long["is_home"] = 1

    away_long = base[[
        "fixture_id", "date", "league_id", "season",
        "away_id", "away_team", "goals_away", "goals_home",
        "away_corners", "home_corners", "away_cards", "home_cards",
        "btts", "over25", "total_goals", "total_corners", "total_cards"
    ]].copy()

    away_long.rename(columns={
        "away_id": "team_id", "away_team": "team_name",
        "goals_away": "gf", "goals_home": "ga",
        "away_corners": "cf", "home_corners": "ca",
        "away_cards": "cards_f", "home_cards": "cards_a"
    }, inplace=True)

    away_long["is_home"] = 0

    long_df = pd.concat([home_long, away_long], ignore_index=True)
    long_df = long_df.sort_values(["team_id", "date"])

    windows = [5, 10]

    for w in windows:
        long_df[f"gf_avg_{w}"] = (
            long_df.groupby("team_id")["gf"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"ga_avg_{w}"] = (
            long_df.groupby("team_id")["ga"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"btts_rate_{w}"] = (
            long_df.groupby("team_id")["btts"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"over25_rate_{w}"] = (
            long_df.groupby("team_id")["over25"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"corners_for_avg_{w}"] = (
            long_df.groupby("team_id")["cf"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"corners_against_avg_{w}"] = (
            long_df.groupby("team_id")["ca"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"cards_for_avg_{w}"] = (
            long_df.groupby("team_id")["cards_f"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )
        long_df[f"cards_against_avg_{w}"] = (
            long_df.groupby("team_id")["cards_a"].rolling(w, min_periods=w).mean().reset_index(level=0, drop=True).shift(1)
        )

    return long_df


# ---------------------------------------------------------
# Merge features back to fixtures
# ---------------------------------------------------------
def build_feature_table(fixtures_df, stats_df):
    matches = fixtures_df.merge(stats_df, on="fixture_id", how="left")
    long_df = add_team_rolling_features(matches)

    feat_cols = [c for c in long_df.columns if c.endswith(("_5", "_10"))]

    home_feats = long_df[long_df["is_home"] == 1][["fixture_id"] + feat_cols].copy()
    home_feats.columns = ["fixture_id"] + [f"home_{c}" for c in feat_cols]

    away_feats = long_df[long_df["is_home"] == 0][["fixture_id"] + feat_cols].copy()
    away_feats.columns = ["fixture_id"] + [f"away_{c}" for c in feat_cols]

    final = (
        matches.merge(home_feats, on="fixture_id", how="left")
               .merge(away_feats, on="fixture_id", how="left")
    )

    needed = [c for c in final.columns if c.startswith(("home_gf_avg_5", "away_gf_avg_5"))]
    final = final.dropna(subset=needed)

    return final


# ---------------------------------------------------------
# Export 4 training datasets
# ---------------------------------------------------------
def export_training_sets(df):
    df["over25_label"] = ((df["goals_home"] + df["goals_away"]) > 2.5).astype(int)
    df["btts_label"] = ((df["goals_home"] > 0) & (df["goals_away"] > 0)).astype(int)
    df["corners_over95_label"] = ((df.get("home_corners", 0) + df.get("away_corners", 0)) > 9.5).astype(int)
    df["cards_over35_label"] = (
        (df.get("home_yellow", 0) + df.get("away_yellow", 0) +
         df.get("home_red", 0) + df.get("away_red", 0)) > 3.5
    ).astype(int)

    feature_cols = [c for c in df.columns if c.startswith(("home_", "away_"))]

    common_cols = [
        "fixture_id", "date", "league_id", "season",
        "home_team", "away_team",
        "goals_home", "goals_away",
        "home_corners", "away_corners",
        "home_yellow", "away_yellow", "home_red", "away_red",
    ] + feature_cols

    # Export all 4 datasets
    df[common_cols + ["over25_label"]].to_csv(OUT_DIR / "training_goals_over25.csv", index=False)
    df[common_cols + ["btts_label"]].to_csv(OUT_DIR / "training_btts.csv", index=False)
    df[common_cols + ["corners_over95_label"]].to_csv(OUT_DIR / "training_corners_over95.csv", index=False)
    df[common_cols + ["cards_over35_label"]].to_csv(OUT_DIR / "training_cards_over35.csv", index=False)

    print("\n=== TRAINING DATASETS WRITTEN ===")
    print("Goals O2.5 :", len(df))
    print("BTTS       :", len(df))
    print("Corners    :", len(df))
    print("Cards      :", len(df))
    print("Output dir :", OUT_DIR)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------
def main():
    print("=== footy_oracle V2 REAL Dataset Builder (FIXED) ===")
    print("RAW_DIR:", RAW_DIR)

    fixtures_df = load_all_fixtures()
    print("Loaded fixtures:", len(fixtures_df))

    stats_df = load_all_stats()
    print("Loaded stats rows:", len(stats_df))

    feature_df = build_feature_table(fixtures_df, stats_df)
    print("Built feature table:", len(feature_df))

    export_training_sets(feature_df)


if __name__ == "__main__":
    main()

