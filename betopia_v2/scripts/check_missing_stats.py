import os
import json

RAW_PATH = "../raw/match_stats_full"

def is_corrupt(filepath):
    """A stats file is corrupt if it's tiny or invalid JSON."""
    if os.path.getsize(filepath) < 2000:  # ~2KB threshold
        return True
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        # If file loads but is empty or missing important fields
        if not isinstance(data, dict) or len(data.keys()) < 2:
            return True
    except:
        return True
    return False

def main():
    print("=== footy_oracle Stats Integrity Report ===")

    if not os.path.exists(RAW_PATH):
        print(f"ERROR: Stats folder not found: {RAW_PATH}")
        return

    all_files = [
        f for f in os.listdir(RAW_PATH)
        if f.startswith("stats_") and f.endswith(".json")
    ]
    total = len(all_files)

    corrupt_files = []
    for filename in all_files:
        full_path = os.path.join(RAW_PATH, filename)
        if is_corrupt(full_path):
            corrupt_files.append(filename)

    print(f"Total stats files found: {total}")
    print(f"Corrupt files (<2kb or invalid JSON): {len(corrupt_files)}")

    if corrupt_files:
        print("\nExamples of corrupt files:")
        for f in corrupt_files[:10]:
            print(" -", f)

    print("\nScan complete.")
    print("You can safely re-run ingestion to fix missing or corrupt files.")

if __name__ == "__main__":
    main()

