"""
rebuild_cards_from_events.py

Rebuilds yellow/red card counts for each fixture using event files only.

Input:
    footy_oracle_v2/raw/events_all/*.json
    footy_oracle_v2/derived/dataset_v2.csv

Output:
    footy_oracle_v2/derived/dataset_v2_cards_fixed.csv

Why?
    Your card stats were missing/incorrect in stats files.
    Event logs ALWAYS contain proper card events.
"""

import json
from pathlib import Path
import pandas as pd

EVENTS_DIR = Path("footy_oracle_v2/raw/events_all")
DATASET_FILE = Path("footy_oracle_v2/derived/dataset_v2.csv")
OUTPUT_FILE = Path("footy_oracle_v2/derived/dataset_v2_cards_fixed.csv")


def extract_card_data(event_path):
    """
    Read one events_X.json file and count cards:
      Yellow cards
      Red cards
    Per team (home/away)
    """
    try:
        with open(event_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except:
        return None

    fixture_id = data.get("fixture_id", None)
    if fixture_id is None:
        return None

    events = data.get("events", [])

    yellow_home = yellow_away = 0
    red_home = red_away = 0

    for ev in events:
        etype = ev.get("type", "").lower()
        etype_detail = ev.get("detail", "").lower()
        team_side = ev.get("team_side", "").lower()  # "home" or "away"

        if etype == "card":
            if "yellow" in etype_detail:
                if team_side == "home":
                    yellow_home += 1
                else:
                    yellow_away += 1

            if "red" in etype_detail:
                if team_side == "home":
                    red_home += 1
                else:
                    red_away += 1

    return {
        "fixture_id": fixture_id,
        "yellow_home": yellow_home,
        "yellow_away": yellow_away,
        "red_home": red_home,
        "red_away": red_away
    }


def main():
    print("=== Rebuilding CARD DATA from events ===")

    if not DATASET_FILE.exists():
        raise FileNotFoundError(f"Missing dataset: {DATASET_FILE}")

    df = pd.read_csv(DATASET_FILE)

    card_rows = []

    for event_file in EVENTS_DIR.glob("*.json"):
        card_data = extract_card_data(event_file)
        if card_data:
            card_rows.append(card_data)

    # Convert to DataFrame
    card_df = pd.DataFrame(card_rows)

    print(f"Extracted card data for {len(card_df)} fixtures.")

    # Merge into main dataset
    merged = df.merge(card_df, on="fixture_id", how="left")

    # Compute cards_total and target label
    merged["cards_total"] = (
        merged["yellow_home"].fillna(0)
        + merged["yellow_away"].fillna(0)
        + (merged["red_home"].fillna(0) + merged["red_away"].fillna(0)) * 2
    )

    merged["cards_over35"] = (merged["cards_total"] >= 4).astype(int)

    # Save
    OUTPUT_FILE.parent.mkdir(exist_ok=True, parents=True)
    merged.to_csv(OUTPUT_FILE, index=False)

    print(f"Saved FIXED cards dataset → {OUTPUT_FILE}")
    print("=== DONE ===")


if __name__ == "__main__":
    main()

