import pandas as pd
from pathlib import Path

DATA_FILE = Path("betopia_v2/data/training_corners_over95.csv")

# SAME LEAK LOGIC USED IN TRAINER
META_EXCLUDE = {
    "fixture_id", "match_id",
    "date", "kickoff", "kickoff_ts", "timestamp",
    "season", "season_id", "league_id",
    "league", "country",
    "home_team", "away_team",
    "home_team_id", "away_team_id",
    "status", "round", "stage",
}

LEAK_PATTERNS = [
    "label",
    "total",
    "score",
    "goals",
    "result",
    "winner",
    "ft_",
    "ht_",
]

def remove_leaks(df, label_col):
    drop_cols = [label_col]

    for c in df.columns:
        if c in META_EXCLUDE:
            drop_cols.append(c)

    for c in df.columns:
        lc = c.lower()
        if any(pat in lc for pat in LEAK_PATTERNS):
            if c not in drop_cols:
                drop_cols.append(c)

    return df.drop(columns=drop_cols, errors="ignore")

def whitelist_features(df):
    allowed = [
        c for c in df.columns
        if c.startswith("home_") or c.startswith("away_")
    ]
    return df[allowed].select_dtypes(include=["number"]).columns.tolist()

# LOAD CSV
df = pd.read_csv(DATA_FILE)

# CORNERS LABEL NAME FROM YOUR REAL TRAINER
label_col = "corners_over95_label"

df_clean = remove_leaks(df, label_col)
final_features = whitelist_features(df_clean)

print("\n==============================")
print("FEATURES USED BY TRAINER (46)")
print("==============================\n")

for f in final_features:
    tag = ""
    lf = f.lower()
    if "corners" in lf:
        tag = "   <-- POSSIBLE LEAK (corners)"
    if "cards" in lf:
        tag = "   <-- POSSIBLE LEAK (cards)"
    print(f + tag)

print(f"\nTotal features: {len(final_features)}")
