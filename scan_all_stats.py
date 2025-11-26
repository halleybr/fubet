import json
import pandas as pd
from pathlib import Path
from collections import defaultdict

ROOT = Path("betopia_v2")

files = list(ROOT.rglob("*.json")) + list(ROOT.rglob("*.csv"))

print(f"\n📊 Found {len(files)} files to scan.\n")

all_keys = set()
file_keys = defaultdict(set)

def add_keys_from_dict(d, prefix=""):
    keys = []
    for k, v in d.items():
        full = f"{prefix}{k}"
        keys.append(full)
        if isinstance(v, dict):
            keys.extend(add_keys_from_dict(v, prefix=full + "."))
    return keys

for f in files:
    try:
        if f.suffix == ".json":
            try:
                # Try normal JSON first
                with open(f, "r", encoding="utf-8") as j:
                    data = json.load(j)
            except:
                # Fallback for BOM issues
                with open(f, "r", encoding="utf-8-sig") as j:
                    data = json.load(j)

            if isinstance(data, dict):
                keys = add_keys_from_dict(data)
                for k in keys:
                    all_keys.add(k)
                    file_keys[f.name].add(k)

            elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                keys = add_keys_from_dict(data[0])
                for k in keys:
                    all_keys.add(k)
                    file_keys[f.name].add(k)

        elif f.suffix == ".csv":
            df = pd.read_csv(f, nrows=1, low_memory=False)
            for c in df.columns:
                all_keys.add(c)
                file_keys[f.name].add(c)

    except Exception as e:
        # We do NOT stop scanning — we continue
        print(f"⚠️ Skipped {f}: {e}")
        continue

# Group keys by type
groups = defaultdict(list)
for k in all_keys:
    lk = k.lower()
    if "shot" in lk:
        groups["Shots"].append(k)
    elif "xg" in lk:
        groups["xG"].append(k)
    elif "possession" in lk:
        groups["Possession"].append(k)
    elif "ppda" in lk or "press" in lk:
        groups["Pressing"].append(k)
    elif "foul" in lk:
        groups["Fouls"].append(k)
    elif "corner" in lk:
        groups["Corners"].append(k)
    elif "card" in lk:
        groups["Cards"].append(k)
    elif "goal" in lk:
        groups["Goals"].append(k)
    else:
        groups["Other"].append(k)

print("\n==========================")
print("🔥 ALL UNIQUE STAT FIELDS FOUND")
print("==========================\n")

for group, items in groups.items():
    print(f"\n=== {group} ({len(items)}) ===")
    for item in sorted(items):
        print("  " + item)

print("\n\nDone. All stats scanned.\n")
