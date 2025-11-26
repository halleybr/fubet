import json
import pandas as pd
from pathlib import Path
import random

ROOT = Path("betopia_v2")

# Find all JSON stat files
json_files = list(ROOT.rglob("*stats*.json")) + list(ROOT.rglob("*stat*.json"))

if len(json_files) == 0:
    raise Exception("No stat JSON files found under betopia_v2")

# Pick 10 random files
sample = random.sample(json_files, min(10, len(json_files)))

all_keys = set()

def extract_keys(obj, prefix=""):
    keys = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}{k}"
            keys.append(full)
            if isinstance(v, dict):
                keys.extend(extract_keys(v, prefix=full + "."))
            elif isinstance(v, list) and len(v) > 0 and isinstance(v[0], dict):
                keys.extend(extract_keys(v[0], prefix=full + "."))
    return keys

print("\n📌 Scanning these 10 files:")
for f in sample:
    print("  -", f)

print("\n📊 Extracting stat keys...\n")

for f in sample:
    try:
        with open(f, "r", encoding="utf-8") as j:
            data = json.load(j)
    except:
        with open(f, "r", encoding="utf-8-sig") as j:
            data = json.load(j)

    if isinstance(data, dict):
        keys = extract_keys(data)
        for k in keys:
            all_keys.add(k)

    elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
        keys = extract_keys(data[0])
        for k in keys:
            all_keys.add(k)

print("🔥 UNIQUE KEYS FOUND ACROSS 10 FILES:")
for k in sorted(all_keys):
    print("  " + k)

print(f"\nTotal unique keys found: {len(all_keys)}\n")
