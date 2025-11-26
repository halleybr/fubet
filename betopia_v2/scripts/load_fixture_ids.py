import json
from pathlib import Path

FIXTURES_DIR = Path("footy_oracle_v2/raw/fixtures")

fixture_ids = []

for fpath in FIXTURES_DIR.glob("fixtures_*.json"):
    with open(fpath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # FIX: your data is inside "response"
    for item in data.get("response", []):
        try:
            fid = item["fixture"]["id"]
            fixture_ids.append(fid)
        except:
            pass

print("Total fixture IDs found:", len(fixture_ids))
print("First 20 IDs:", fixture_ids[:20])
