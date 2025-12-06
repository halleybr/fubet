import json
from pathlib import Path
import pandas as pd

OUTPUT_CSV = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\prediction\todays_features_v27.csv")
FEATURES_CONFIG = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\models\features_used_v26_strict.json")

META_COLS = ["match_id", "league", "country", "kickoff", "home_team", "away_team"]

def main():
    print("=== Footy Oracle V3 — Stub Today's Features Builder (v27 FINAL) ===")
    print(f"Output: {OUTPUT_CSV}")

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    # Read features list
    features_data = json.loads(FEATURES_CONFIG.read_text(encoding="utf-8"))
    if isinstance(features_data, dict) and "features" in features_data:
        feature_names = features_data["features"]
    elif isinstance(features_data, list):
        feature_names = features_data
    else:
        feature_names = []

    odds_cols = [
        "odds_over25",
        "odds_btts",
        "odds_corners_over95",
        "odds_cards_over35",
        "betbuilder_odds",
    ]

    final_cols = META_COLS + feature_names + odds_cols

    # CREATE EMPTY CSV WITH ONLY HEADERS — ZERO ROWS
    df = pd.DataFrame({col: pd.Series(dtype="float") for col in final_cols})

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"[OK] Wrote ZERO-ROW stub CSV with {len(df.columns)} columns.")
    print("[OK] Ready for prediction engine.")

if __name__ == "__main__":
    main()
