"""
flatten_match_stats_v25.py

Flattens API-Football fixture statistics JSONs into a team-level CSV:

Output:
footy_oracle_v2/derived/stats/match_team_stats_flat_v25.csv

Columns:
fixture_id, team_id, <18 stat columns>

Safe:
- Handles utf-8 BOM
- Skips corrupt files
- Converts % strings to floats
"""

import json
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np
import re

ROOT = Path("footy_oracle_v2")
RAW_DIR = ROOT / "raw"
OUT_DIR = ROOT / "derived" / "stats"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Find likely statistics files
json_files = []
if RAW_DIR.exists():
    json_files = list(RAW_DIR.rglob("*stat*.json")) + list(RAW_DIR.rglob("*statistics*.json"))
else:
    json_files = list(ROOT.rglob("*stat*.json")) + list(ROOT.rglob("*statistics*.json"))

json_files = list({p for p in json_files})  # dedupe

print(f"\n📌 Found {len(json_files)} candidate stat files.\n")

# Map API stat type -> canonical snake_case column
TYPE_MAP = {
    "Ball Possession": "ball_possession",
    "Blocked Shots": "blocked_shots",
    "Corner Kicks": "corner_kicks",
    "Fouls": "fouls",
    "Goalkeeper Saves": "goalkeeper_saves",
    "Offsides": "offsides",
    "Passes %": "passes_pct",
    "Passes accurate": "passes_accurate",
    "Red Cards": "red_cards",
    "Shots insidebox": "shots_inside_box",
    "Shots off Goal": "shots_off_goal",
    "Shots on Goal": "shots_on_goal",
    "Shots outsidebox": "shots_outside_box",
    "Total Shots": "total_shots",
    "Total passes": "total_passes",
    "Yellow Cards": "yellow_cards",
    "expected_goals": "expected_goals",
    "goals_prevented": "goals_prevented",
}

CANONICAL_COLS = list(TYPE_MAP.values())

def to_number(v):
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip()
        if s.endswith("%"):
            s = s.replace("%", "").strip()
        if s == "" or s.lower() == "null" or s.lower() == "none":
            return np.nan
        try:
            return float(s)
        except:
            return np.nan
    return np.nan

def safe_load_json(p: Path):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        with open(p, "r", encoding="utf-8-sig") as f:
            return json.load(f)

rows = []
errors = 0
scanned = 0

for p in json_files:
    scanned += 1
    try:
        data = safe_load_json(p)

        if not isinstance(data, dict):
            continue

        # fixture id from parameters if present
        fixture_id = None
        params = data.get("parameters") or {}
        fixture_id = params.get("fixture")

        # fallback: try to read digits from filename
        if fixture_id is None:
            m = re.search(r"(\d{4,})", p.stem)
            if m:
                fixture_id = int(m.group(1))
        if fixture_id is None:
            continue

        resp = data.get("response")
        if not isinstance(resp, list) or len(resp) == 0:
            continue

        for team_block in resp:
            team = team_block.get("team") or {}
            team_id = team.get("id")
            if team_id is None:
                continue

            stats = team_block.get("statistics") or []
            stat_vals = {c: np.nan for c in CANONICAL_COLS}

            for item in stats:
                if not isinstance(item, dict):
                    continue
                t = item.get("type")
                v = item.get("value")
                if t in TYPE_MAP:
                    key = TYPE_MAP[t]
                    stat_vals[key] = to_number(v)

            row = {"fixture_id": int(fixture_id), "team_id": int(team_id)}
            row.update(stat_vals)
            rows.append(row)

    except Exception:
        errors += 1
        continue

    if scanned % 5000 == 0:
        print(f"  scanned {scanned}/{len(json_files)} ... rows={len(rows)} errors={errors}")

df = pd.DataFrame(rows)
if df.empty:
    raise RuntimeError("No stats extracted. Check file patterns/paths.")

# Deduplicate in case of duplicates
df = df.drop_duplicates(subset=["fixture_id", "team_id"])

out_path = OUT_DIR / "match_team_stats_flat_v25.csv"
df.to_csv(out_path, index=False)

print("\n✅ Flatten complete.")
print("Rows:", len(df))
print("Saved →", out_path)
