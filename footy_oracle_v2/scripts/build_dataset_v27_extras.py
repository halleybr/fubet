import pandas as pd
from pathlib import Path

BASE = Path("C:/Users/Danny/football-betting-ai-system/footy_oracle_v2")

SRC = BASE / "derived" / "training" / "global_training_dataset_v26.csv"
DEST = BASE / "derived" / "training" / "global_training_dataset_v27_extras.csv"

print(f"Loading source dataset: {SRC}")
df = pd.read_csv(SRC)

# Add independent placeholder labels (do NOT affect the 4 core bet models)
if "red_card_label" not in df.columns:
    df["red_card_label"] = 0

if "bookings_points_label" not in df.columns:
    df["bookings_points_label"] = 0

if "win_by_2_label" not in df.columns:
    df["win_by_2_label"] = 0

df.to_csv(DEST, index=False)
print(f"SAVED: {DEST}")
print(f"Rows: {len(df)}")
print("V27 EXTRAS DATASET CREATED AND ISOLATED FROM PRODUCTION.")
