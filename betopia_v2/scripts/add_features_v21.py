"""
footy_oracle V2.1 Feature Adder (SAFE / ADDITIVE)

What it does:
1) Auto-finds the latest/biggest global feature table CSV.
2) Tries to add as many NEW pre-match rolling/context features as possible from existing stats columns.
3) Never overwrites existing columns.
4) Outputs a NEW augmented feature table CSV.

If a column does not exist in your table (e.g., xG, possession),
it is skipped safely.

Run:
python footy_oracle_v2/scripts/add_features_v21.py
"""

import re
import sys
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DERIVED_DIR = ROOT / "derived"
DATA_DIR = ROOT / "data"

# ------------------------------------------------------------
# 1) Find latest/biggest global feature table
# ------------------------------------------------------------
def find_feature_table():
    candidates = []
    for d in [DERIVED_DIR, DATA_DIR, ROOT]:
        if not d.exists():
            continue
        for p in d.rglob("*.csv"):
            name = p.name.lower()
            if any(k in name for k in ["global", "feature", "features", "table"]):
                try:
                    sz = p.stat().st_size
                except:
                    sz = 0
                candidates.append((sz, p))
    if not candidates:
        raise FileNotFoundError("Could not auto-find a global feature table CSV. Put it in footy_oracle_v2/derived/ and re-run.")
    candidates.sort(reverse=True)
    return candidates[0][1]

FEATURE_TABLE_PATH = find_feature_table()

print(f"\n✅ Using feature table: {FEATURE_TABLE_PATH}")

df = pd.read_csv(FEATURE_TABLE_PATH)

# ------------------------------------------------------------
# 2) Helper: create rolling windows for a prefixed column set
# ------------------------------------------------------------
def add_rolling_features(df, base_cols, windows=(3,5,10), prefix_filter=("home_", "away_")):
    added = []
    for col in base_cols:
        if col not in df.columns:
            continue

        # only process home_/away_ columns if requested
        if prefix_filter and not col.startswith(prefix_filter):
            continue

        # We assume rows are already chronologically ordered per team in your table
        # because V2 builder did that. So rolling on grouped team ids is safe if available.
        # If no team id columns exist, we fallback to simple rolling (still pre-match safe
        # only if your table is team-ordered; your V2 builder is).
        side = "home" if col.startswith("home_") else "away"
        team_id_col = f"{side}_id" if f"{side}_id" in df.columns else None

        for w in windows:
            new_name = f"{col}_avg_{w}"
            if new_name in df.columns:
                continue

            if team_id_col:
                df[new_name] = (
                    df.groupby(team_id_col)[col]
                      .shift(1)
                      .rolling(w, min_periods=1)
                      .mean()
                      .reset_index(level=0, drop=True)
                )
            else:
                # fallback: shift then rolling on full table
                df[new_name] = df[col].shift(1).rolling(w, min_periods=1).mean()

            added.append(new_name)

            # std (consistency)
            std_name = f"{col}_std_{w}"
            if std_name not in df.columns:
                if team_id_col:
                    df[std_name] = (
                        df.groupby(team_id_col)[col]
                          .shift(1)
                          .rolling(w, min_periods=1)
                          .std()
                          .reset_index(level=0, drop=True)
                    )
                else:
                    df[std_name] = df[col].shift(1).rolling(w, min_periods=1).std()
                added.append(std_name)

    return added

# ------------------------------------------------------------
# 3) Define feature families we want to add
#    We only add if source columns exist.
# ------------------------------------------------------------
# These names are common in stats files; your table may already include some.
CANDIDATE_BASE_COLS = [
    # xG family
    "home_xg", "away_xg", "home_xga", "away_xga",
    # shots
    "home_shots", "away_shots", "home_shots_on_target", "away_shots_on_target",
    # possession / pressing
    "home_possession", "away_possession", "home_ppda", "away_ppda",
    # fouls / discipline (pre-match trend)
    "home_fouls", "away_fouls",
    # corners/cards raw trends (ONLY rolling will be used by trainer whitelist)
    "home_corners_for", "away_corners_for",
    "home_corners_against", "away_corners_against",
    "home_cards_for", "away_cards_for",
    "home_cards_against", "away_cards_against",
]

print("\n🔧 Adding rolling averages/std for available base cols...")
added_roll = add_rolling_features(df, CANDIDATE_BASE_COLS, windows=(3,5,10))
print(f"   Added rolling features: {len(added_roll)}")

# ------------------------------------------------------------
# 4) Momentum / deltas (difference between short and long form)
# ------------------------------------------------------------
def add_momentum(df, pairs):
    added = []
    for short_col, long_col, out_col in pairs:
        if short_col in df.columns and long_col in df.columns and out_col not in df.columns:
            df[out_col] = df[short_col] - df[long_col]
            added.append(out_col)
    return added

momentum_pairs = [
    ("home_gf_avg_3", "home_gf_avg_10", "home_gf_momentum"),
    ("away_gf_avg_3", "away_gf_avg_10", "away_gf_momentum"),
    ("home_ga_avg_3", "home_ga_avg_10", "home_ga_momentum"),
    ("away_ga_avg_3", "away_ga_avg_10", "away_ga_momentum"),
    ("home_corners_for_avg_3", "home_corners_for_avg_10", "home_corners_momentum"),
    ("away_corners_for_avg_3", "away_corners_for_avg_10", "away_corners_momentum"),
    ("home_cards_for_avg_3", "home_cards_for_avg_10", "home_cards_momentum"),
    ("away_cards_for_avg_3", "away_cards_for_avg_10", "away_cards_momentum"),
]

print("\n⚡ Adding momentum features where possible...")
added_mom = add_momentum(df, momentum_pairs)
print(f"   Added momentum features: {len(added_mom)}")

# ------------------------------------------------------------
# 5) League context (if league aggregates exist)
# ------------------------------------------------------------
def add_league_context(df):
    added = []
    if "league_id" in df.columns and "date" in df.columns:
        # Convert date if needed
        try:
            df["date"] = pd.to_datetime(df["date"])
        except:
            pass

        # We compute rolling league baselines from past matches only
        for metric in ["label_goals", "label_btts", "label_corners", "label_cards"]:
            if metric in df.columns:
                out = f"league_{metric}_rate_20"
                if out not in df.columns:
                    df[out] = (
                        df.groupby("league_id")[metric]
                          .shift(1)
                          .rolling(20, min_periods=5)
                          .mean()
                          .reset_index(level=0, drop=True)
                    )
                    added.append(out)
    return added

print("\n🌍 Adding league context if source labels exist...")
added_league = add_league_context(df)
print(f"   Added league context: {len(added_league)}")

# ------------------------------------------------------------
# 6) Rest / fatigue (if kickoff_ts exists)
# ------------------------------------------------------------
def add_rest_features(df):
    added = []
    for side in ["home", "away"]:
        tid = f"{side}_id"
        ts = "kickoff_ts" if "kickoff_ts" in df.columns else "timestamp" if "timestamp" in df.columns else None
        if tid in df.columns and ts:
            out = f"{side}_days_since_last_match"
            if out not in df.columns:
                # Assume ts is unix seconds or datetime
                s = df[ts]
                if np.issubdtype(s.dtype, np.number):
                    dt = pd.to_datetime(s, unit="s", errors="coerce")
                else:
                    dt = pd.to_datetime(s, errors="coerce")
                df[out] = (
                    dt - dt.groupby(df[tid]).shift(1)
                ).dt.total_seconds() / (3600*24)
                added.append(out)
    if "home_days_since_last_match" in df.columns and "away_days_since_last_match" in df.columns:
        if "rest_diff" not in df.columns:
            df["rest_diff"] = df["home_days_since_last_match"] - df["away_days_since_last_match"]
            added.append("rest_diff")
    return added

print("\n🛌 Adding rest/fatigue features if timestamps exist...")
added_rest = add_rest_features(df)
print(f"   Added rest features: {len(added_rest)}")

# ------------------------------------------------------------
# 7) Save augmented table
# ------------------------------------------------------------
out_path = FEATURE_TABLE_PATH.with_name(FEATURE_TABLE_PATH.stem + "_v21_augmented.csv")
df.to_csv(out_path, index=False)

print("\n✅ V2.1 augmented feature table saved:")
print(out_path)
print("\nDone.")
