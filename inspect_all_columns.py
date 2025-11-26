import pandas as pd
from pathlib import Path

# Automatically locate your biggest feature table
root = Path(".")
candidates = []
for p in root.rglob("*.csv"):
    name = p.name.lower()
    if "global" in name or "training" in name or "feature" in name:
        try:
            size = p.stat().st_size
        except:
            size = 0
        candidates.append((size, p))

if not candidates:
    raise Exception("No global/feature/training CSVs found!")

candidates.sort(reverse=True)
path = candidates[0][1]

print(f"\n📌 Inspecting: {path}\n")

df = pd.read_csv(path, low_memory=False)

cols = df.columns.tolist()

print(f"Total columns: {len(cols)}\n")

groups = {
    "Goals-related": [],
    "BTTS-related": [],
    "Corners-related": [],
    "Cards-related": [],
    "xG-related": [],
    "Shots-related": [],
    "Possession/Pressing": [],
    "Fouls-related": [],
    "Momentum / Rolling": [],
    "Team IDs": [],
    "Meta data": [],
    "Unknown / Other": [],
}

for c in cols:
    lc = c.lower()
    if "xg" in lc:
        groups["xG-related"].append(c)
    elif "shot" in lc:
        groups["Shots-related"].append(c)
    elif "posses" in lc or "ppda" in lc or "press" in lc:
        groups["Possession/Pressing"].append(c)
    elif "foul" in lc:
        groups["Fouls-related"].append(c)
    elif "corner" in lc:
        groups["Corners-related"].append(c)
    elif "card" in lc:
        groups["Cards-related"].append(c)
    elif "goal" in lc or "gf_" in lc or "ga_" in lc:
        groups["Goals-related"].append(c)
    elif "btts" in lc:
        groups["BTTS-related"].append(c)
    elif "avg" in lc or "rolling" in lc or "rate" in lc:
        groups["Momentum / Rolling"].append(c)
    elif c.endswith("_id"):
        groups["Team IDs"].append(c)
    elif any(meta in lc for meta in ["fixture", "date", "league", "season", "team", "kickoff", "status", "timestamp"]):
        groups["Meta data"].append(c)
    else:
        groups["Unknown / Other"].append(c)

for group, items in groups.items():
    print(f"=== {group} ({len(items)}) ===")
    for i in items:
        print("  " + i)
    print()
