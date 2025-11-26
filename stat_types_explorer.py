import json
from pathlib import Path
import random

ROOT = Path("betopia_v2")

# Find all statistics json files
json_files = list(ROOT.rglob("*stat*.json")) + list(ROOT.rglob("*statistics*.json"))

if not json_files:
    raise Exception("No statistics files found!")

# Sample 50 to see ALL stat types
sample = random.sample(json_files, min(50, len(json_files)))

stat_types = set()

def extract_types(stats):
    for item in stats:
        if isinstance(item, dict) and "type" in item:
            stat_types.add(item["type"])

for f in sample:
    try:
        with open(f, "r", encoding="utf-8") as j:
            data = json.load(j)
    except:
        with open(f, "r", encoding="utf-8-sig") as j:
            data = json.load(j)

    # Try structure 1: {"response": [{"statistics": [...]}]}
    if isinstance(data, dict) and "response" in data:
        resp = data["response"]
        if isinstance(resp, list) and len(resp) > 0:
            for team_block in resp:  # Home + Away teams
                if "statistics" in team_block:
                    extract_types(team_block["statistics"])

    # Try structure 2: list of dicts
    elif isinstance(data, list) and len(data) > 0:
        block = data[0]
        if "statistics" in block:
            extract_types(block["statistics"])

print("\n🔥 ALL STATISTIC TYPES FOUND ACROSS SAMPLE:")
print("==========================================\n")

for t in sorted(stat_types):
    print("  " + t)

print(f"\nTotal unique stat types: {len(stat_types)}\n")
