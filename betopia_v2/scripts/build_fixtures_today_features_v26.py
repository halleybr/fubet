import pandas as pd
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

# INPUT: must be fixtures_today_v26.csv from /derived/today
IN_FILE = ROOT / "derived" / "today" / "fixtures_today_v26.csv"

# OUTPUT: enriched features
OUT_FILE = ROOT / "derived" / "today" / "fixtures_today_features_v26.csv"

# strict 108 features list
FEATURES_FILE = ROOT / "models" / "features_used_v26_strict.json"

def load_features():
    with open(FEATURES_FILE, "r") as f:
        return json.load(f)

def main():
        print("Loading strict features:", FEATURES_FILE)
        features = load_features()
        print("Strict features:", len(features))

        print("Loading RAW fixtures:", IN_FILE)
        df = pd.read_csv(IN_FILE)

        # Add required strict features (zero filled)
        for f in features:
            if f not in df.columns:
                df[f] = 0.0

        missing = df[features].isna().any(axis=1).sum()
        print("Fixtures with ANY missing strict feature:", missing, "/", len(df))

        df.to_csv(OUT_FILE, index=False)
        print("Saved:", OUT_FILE)

if __name__ == "__main__":
    main()
