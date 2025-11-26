import pandas as pd
from pathlib import Path

print("🔄 Loading V2.5 dataset + label files...")

BASE = Path("C:/Users/Danny/football-betting-ai-system")

# =============================================================
# INPUT FILES
# =============================================================
FEATURES_V25 = BASE / "footy_oracle_v2/derived/training/global_training_dataset_v25.csv"

LABEL_OVER25 = BASE / "footy_oracle_v2/data/training_goals_over25.csv"
LABEL_BTTS = BASE / "footy_oracle_v2/data/training_btts.csv"
LABEL_CORNERS = BASE / "footy_oracle_v2/data/training_corners_over95.csv"
LABEL_CARDS = BASE / "footy_oracle_v2/data/training_cards_over35.csv"

# =============================================================
# OUTPUT
# =============================================================
OUTFILE = BASE / "footy_oracle_v2/derived/training/global_training_dataset_v25_train.csv"

# =============================================================
# LOAD V2.5 FEATURES
# =============================================================
df = pd.read_csv(FEATURES_V25)
df.columns = [c.strip() for c in df.columns]
print("✔ Loaded V2.5:", df.shape)

# =============================================================
# FUNCTION TO LOAD LABEL FILES
# =============================================================
def extract_label(path, expected_label):
    d = pd.read_csv(path)
    d.columns = [c.strip() for c in d.columns]

    if expected_label not in d.columns:
        raise ValueError(f"❌ Label column '{expected_label}' missing in {path}")

    return d[["fixture_id", expected_label]].copy()


# =============================================================
# LOAD LABELS
# =============================================================
labels_over25 = extract_label(LABEL_OVER25, "over25_label")
labels_btts = extract_label(LABEL_BTTS, "btts_label")
labels_corners = extract_label(LABEL_CORNERS, "corners_over95_label")
labels_cards = extract_label(LABEL_CARDS, "cards_over35_label")

print("✔ Labels extracted.")

# =============================================================
# MERGE LABELS INTO V2.5 FEATURES
# =============================================================
df2 = df.merge(labels_over25, on="fixture_id", how="left")
df2 = df2.merge(labels_btts, on="fixture_id", how="left")
df2 = df2.merge(labels_corners, on="fixture_id", how="left")
df2 = df2.merge(labels_cards, on="fixture_id", how="left")

print("✔ After merge:", df2.shape)

# =============================================================
# DROP ROWS WITHOUT ANY LABEL
# =============================================================
before = len(df2)
df2 = df2.dropna(subset=[
    "over25_label",
    "btts_label",
    "corners_over95_label",
    "cards_over35_label"
])
after = len(df2)

print(f"✔ Dropped unlabeled rows: {before - after}")
print(f"✔ Final training rows: {after}")

# =============================================================
# SAVE TRAINING CSV
# =============================================================
df2.to_csv(OUTFILE, index=False)
print(f"💾 Saved → {OUTFILE}")
