import os
import json
import pandas as pd
from pathlib import Path

BASE = Path("footy_oracle_v2")
FIXTURES_DIR = BASE / "raw" / "fixtures"
OUTFILE = FIXTURES_DIR / "fixtures_index.csv"

rows = []

for file in FIXTURES_DIR.glob("fixtures_*.json"):
    data = json.loads(file.read_text())
    league_filename = file.name.replace("fixtures_", "").replace(".json", "")

    parts = league_filename.split("_")
    league_name = "_".join(parts[:-1])
    season = parts[-1]

    fixtures = data.get("response", [])

    for f in fixtures:
        fixture = f.get("fixture", {})
        match_id = str(fixture.get("id"))

        rows.append({
            "match_id": match_id,
            "league": league_name,
            "season": season
        })

df = pd.DataFrame(rows)
df.to_csv(OUTFILE, index=False)

print("DONE:", len(df), "fixtures")
