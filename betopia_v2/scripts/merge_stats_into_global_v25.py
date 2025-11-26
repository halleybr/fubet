"""
merge_stats_into_global_v25.py

1) Auto-finds latest/biggest global feature/training table CSV
2) Loads flattened team stats (match_team_stats_flat_v25.csv)
3) Merges stats into home_ and away_ sides using fixture_id + home_id/away_id
4) Builds rolling 3/5/10 averages for the new stats (pre-match safe)
5) Saves augmented global dataset:
   footy_oracle_v2/derived/training/global_training_dataset_v25.csv
"""

from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path("footy_oracle_v2")
DERIVED_DIR = ROOT / "derived"
DATA_DIR = ROOT / "data"
STATS_FLAT = ROOT / "derived" / "stats" / "match_team_stats_flat_v25.csv"
OUT_DIR = ROOT / "derived" / "training"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def find_global_table():
    candidates = []
    for d in [DERIVED_DIR, DATA_DIR, ROOT]:
        if not d.exists():
            continue
        for p in d.rglob("*.csv"):
            n = p.name.lower()
            if any(k in n for k in ["global", "training", "feature", "features", "dataset"]):
                try:
                    candidates.append((p.stat().st_size, p))
                except:
                    pass
    candidates.sort(reverse=True)
    if not candidates:
        raise FileNotFoundError("Could not find a global feature/training CSV.")
    return candidates[0][1]

GLOBAL_PATH = find_global_table()
print(f"\n✅ Using global table: {GLOBAL_PATH}")

# Load base dataset
base = pd.read_csv(GLOBAL_PATH, low_memory=False)

# Load flattened stats
stats = pd.read_csv(STATS_FLAT, low_memory=False)

STAT_COLS = [c for c in stats.columns if c not in ["fixture_id", "team_id"]]

# Merge HOME stats
home_stats = stats.rename(columns={c: f"home_{c}" for c in STAT_COLS})
base = base.merge(
    home_stats,
    left_on=["fixture_id", "home_id"],
    right_on=["fixture_id", "team_id"],
    how="left"
).drop(columns=["team_id"], errors="ignore")

# Merge AWAY stats
away_stats = stats.rename(columns={c: f"away_{c}" for c in STAT_COLS})
base = base.merge(
    away_stats,
    left_on=["fixture_id", "away_id"],
    right_on=["fixture_id", "team_id"],
    how="left",
    suffixes=("", "_dup")
).drop(columns=["team_id"], errors="ignore")

# Remove accidental duplicates
dup_cols = [c for c in base.columns if c.endswith("_dup")]
base = base.drop(columns=dup_cols, errors="ignore")

# Sort chronologically if possible
if "date" in base.columns:
    try:
        base["date"] = pd.to_datetime(base["date"])
        base = base.sort_values("date").reset_index(drop=True)
    except:
        pass

# Build rolling windows for newly merged stats
print("\n🔧 Building rolling windows for new stats...")
NEW_BASE_COLS = [f"home_{c}" for c in STAT_COLS] + [f"away_{c}" for c in STAT_COLS]

def add_rolling(df, col, team_id_col, windows=(3,5,10)):
    added = []
    series = df.groupby(team_id_col)[col]
    for w in windows:
        new_col = f"{col}_avg_{w}"
        if new_col in df.columns:
            continue
        df[new_col] = (
            series.shift(1)
                  .rolling(w, min_periods=1)
                  .mean()
                  .reset_index(level=0, drop=True)
        )
        added.append(new_col)
    return added

added_total = 0
for col in NEW_BASE_COLS:
    if col not in base.columns:
        continue
    team_col = "home_id" if col.startswith("home_") else "away_id"
    base[col] = pd.to_numeric(base[col], errors="coerce")
    added = add_rolling(base, col, team_col)
    added_total += len(added)

print(f"✅ Added rolling features: {added_total}")

# Save V2.5 dataset
out_path = OUT_DIR / "global_training_dataset_v25.csv"
base.to_csv(out_path, index=False)

print("\n✅ V2.5 global dataset saved →")
print(out_path)
