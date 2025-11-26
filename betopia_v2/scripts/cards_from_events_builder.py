import os
import json
import pandas as pd
from pathlib import Path

BASE = Path("footy_oracle_v2")
EVENTS_DIR = BASE / "raw" / "events"
INDEX_FILE = BASE / "raw" / "fixtures" / "fixtures_index.csv"
OUTFILE = BASE / "derived" / "cards" / "cards_dataset.csv"

OUTFILE.parent.mkdir(parents=True, exist_ok=True)

fixtures = pd.read_csv(INDEX_FILE)

rows = []

for _, row in fixtures.iterrows():
    match_id = str(row["match_id"])
    league = str(row["league"])
    season = str(row["season"])

    event_path = EVENTS_DIR / league / season / f"{match_id}.json"

    yellow = 0
    red = 0
    second_yellow = 0

    if event_path.exists():
        try:
            data = json.loads(event_path.read_text())
            events = data.get("events", [])
            for e in events:
                t = e.get("type")
                if t == "yellow_card":
                    yellow += 1
                elif t == "red_card":
                    red += 1
                elif t == "yellow_red":
                    second_yellow += 1
        except:
            pass

    total_cards = yellow + red + second_yellow

    rows.append({
        "match_id": match_id,
        "league": league,
        "season": season,
        "yellow": yellow,
        "red": red,
        "second_yellow": second_yellow,
        "cards_total": total_cards
    })

df = pd.DataFrame(rows)
df.to_csv(OUTFILE, index=False)

print("DONE:", len(df), "matches processed")
