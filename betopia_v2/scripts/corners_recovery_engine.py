import os
import json
import pandas as pd
from pathlib import Path

BASE = Path("footy_oracle_v2")
STATS_DIR = BASE / "raw" / "stats"
EVENTS_DIR = BASE / "raw" / "events"
INDEX_FILE = BASE / "raw" / "fixtures" / "fixtures_index.csv"
OUTFILE = BASE / "derived" / "corners" / "corners_dataset.csv"

OUTFILE.parent.mkdir(parents=True, exist_ok=True)

fixtures = pd.read_csv(INDEX_FILE)

rows = []

for _, row in fixtures.iterrows():
    match_id = str(row["match_id"])
    league = str(row["league"])
    season = str(row["season"])

    stats_path = STATS_DIR / league / season / f"{match_id}.json"
    event_path = EVENTS_DIR / league / season / f"{match_id}.json"

    corners = None

    # 1️⃣ Try from stats
    if stats_path.exists():
        try:
            data = json.loads(stats_path.read_text())
            stats = data.get("statistics", {})
            home = stats.get("home", {})
            away = stats.get("away", {})

            h = home.get("corner_kicks")
            a = away.get("corner_kicks")

            if h is not None and a is not None:
                corners = int(h) + int(a)
        except:
            pass

    # 2️⃣ Try from events
    if corners is None:
        if event_path.exists():
            try:
                data = json.loads(event_path.read_text())
                events = data.get("events", [])
                c = 0
                for e in events:
                    if e.get("type") == "corner":
                        c += 1
                if c > 0:
                    corners = c
            except:
                pass

    # 3️⃣ Fallback
    if corners is None:
        if event_path.exists():
            corners = 0
        else:
            corners = -1

    rows.append({
        "match_id": match_id,
        "league": league,
        "season": season,
        "corners_total": corners
    })

df = pd.DataFrame(rows)
df.to_csv(OUTFILE, index=False)

print("DONE:", len(df), "matches processed")
