import os
import json
import time
import requests
import pandas as pd
from pathlib import Path

# === ABSOLUTE PATHS (NO MORE RELATIVE PATH PROBLEMS) ===

BASE_DIR = Path("C:/Users/Danny/football-betting-ai-system/footy_oracle_v2")
FIXTURES_INDEX = Path("C:/Users/Danny/football-betting-ai-system/footy_oracle_v2/raw/fixtures/fixtures_index.csv")
STATS_BASE = Path("C:/Users/Danny/football-betting-ai-system/footy_oracle_v2/raw/stats")

# === API CONFIG ===
API_KEY = os.getenv("API_FOOTBALL_KEY") or "PASTE_YOUR_API_KEY_HERE"
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

# === RATE LIMIT ===
REQUESTS_PER_SECOND = 5
SLEEP = 1 / REQUESTS_PER_SECOND


def main():
    # Check fixtures index exists
    if not FIXTURES_INDEX.exists():
        print(f"❌ ERROR: Fixtures index not found at: {FIXTURES_INDEX}")
        return

    print(f"📁 Loading fixtures index: {FIXTURES_INDEX}")
    df = pd.read_csv(FIXTURES_INDEX)

    # Ensure proper types
    df["match_id"] = df["match_id"].astype(str)
    df["league"] = df["league"].astype(str)
    df["season"] = df["season"].astype(str)

    total = len(df)
    print(f"🔥 Total fixtures to process: {total}")

    processed = 0
    skipped = 0
    downloaded = 0
    errors = 0

    for _, row in df.iterrows():
        match_id = row["match_id"]
        league = row["league"]
        season = row["season"]

        out_dir = STATS_BASE / league / season
        out_dir.mkdir(parents=True, exist_ok=True)

        out_file = out_dir / f"{match_id}.json"

        # Skip if already exists with >500 bytes (real data)
        if out_file.exists() and out_file.stat().st_size > 500:
            skipped += 1
            processed += 1
            continue

        url = f"{BASE_URL}/fixtures/statistics"
        params = {"fixture": match_id}

        try:
            resp = requests.get(url, headers=HEADERS, params=params, timeout=20)
            data = resp.json()
        except Exception as e:
            print(f"❌ ERROR for fixture {match_id}: {e}")
            errors += 1
            processed += 1
            time.sleep(SLEEP)
            continue

        out_file.write_text(json.dumps(data, indent=2))
        downloaded += 1
        processed += 1

        # Progress log
        if processed % 200 == 0:
            print(f"[{processed}/{total}] downloaded={downloaded}, skipped={skipped}, errors={errors}")

        time.sleep(SLEEP)

    print("\n==== ALL DONE ====")
    print(f"Processed:  {processed}")
    print(f"Downloaded: {downloaded}")
    print(f"Skipped:    {skipped}")
    print(f"Errors:     {errors}")


if __name__ == "__main__":
    main()
