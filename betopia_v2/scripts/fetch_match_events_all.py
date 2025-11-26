import os
import json
import time
import requests
from pathlib import Path

API_KEY = os.getenv("API_FOOTBALL_KEY")

HEADERS = {
    "x-apisports-key": API_KEY,
}

FIXTURES_DIR = Path("footy_oracle_v2/raw/fixtures")
EVENTS_DIR = Path("footy_oracle_v2/raw/events_all")
EVENTS_DIR.mkdir(exist_ok=True, parents=True)


def load_fixture_ids():
    ids = []
    for fpath in FIXTURES_DIR.glob("fixtures_*.json"):
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # FIX HERE: fixture list is inside "response"
        for item in data.get("response", []):
            try:
                fid = item["fixture"]["id"]
                ids.append(fid)
            except:
                pass

    return ids


def download_events(fixture_id):
    url = f"https://v3.football.api-sports.io/fixtures/events?fixture={fixture_id}"
    res = requests.get(url, headers=HEADERS, timeout=10)

    if res.status_code != 200:
        return None

    j = res.json()
    return j.get("response", [])


def main():
    fixture_ids = load_fixture_ids()
    print(f"Total fixtures: {len(fixture_ids)}")

    for i, fid in enumerate(fixture_ids):
        outfile = EVENTS_DIR / f"events_{fid}.json"
        if outfile.exists():
            continue

        events = download_events(fid)

        if events is None:
            print(f"⚠️ Failed: {fid}")
            time.sleep(1)
            continue

        with open(outfile, "w", encoding="utf-8") as f:
            json.dump({"fixture_id": fid, "events": events}, f)

        print(f"[{i+1}/{len(fixture_ids)}] Downloaded events for {fid}")
        time.sleep(1)

    print("=== ALL EVENTS DOWNLOADED ===")


if __name__ == "__main__":
    main()
