import pandas as pd
from pathlib import Path
import shutil

DATA_FILE = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\training\global_training_dataset_v26.csv")


def main():
    print(f"Loading dataset: {DATA_FILE}")
    if not DATA_FILE.exists():
        print(f"ERROR: {DATA_FILE} not found")
        return

    backup = DATA_FILE.with_name(DATA_FILE.stem + "_pre_cards_label_backup.csv")
    if not backup.exists():
        print(f"Creating backup at: {backup}")
        shutil.copy2(DATA_FILE, backup)

    df = pd.read_csv(DATA_FILE)

    required_cols = [
        "home_yellow_cards",
        "away_yellow_cards",
        "home_red_cards",
        "away_red_cards",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        print(f"Missing columns for cards label: {missing}")
        return

    for col in required_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    total_cards = (
        df["home_yellow_cards"]
        + df["away_yellow_cards"]
        + 2 * df["home_red_cards"]
        + 2 * df["away_red_cards"]
    )

    df["label_cards_over35"] = (total_cards >= 4).astype(int)

    print("Label distribution (label_cards_over35):")
    print(df["label_cards_over35"].value_counts(dropna=False))

    df.to_csv(DATA_FILE, index=False)
    print("DONE: wrote label_cards_over35 back to dataset")


if __name__ == "__main__":
    main()
