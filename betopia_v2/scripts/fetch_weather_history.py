import os
import json
import time
import requests

print("=== footy_oracle Test Downloader STARTED ===")

RAW_FIXTURES_PATH = "../raw"
RAW_STATS_PATH = "../raw/match_stats_full"

API_KEY = os.getenv("API_FOOTBALL_KEY")
if not API_KEY:
    print(" ERROR: API_FOOTBALL_KEY not set in environment variables.")
    exit()

HEADERS = {"x-apisports-key": API_KEY}


def load_fixture_ids(limit=100):
    print("Loading fixture IDs...")

    fixture_ids = []

    for filename in os.listdir(RAW_FIXTURES_PATH):
        if not filename.startswith("fixtures_") or not filename.endswith(".json"):
            continue

        file_path = os.path.join(RAW_FIXTURES_PATH, filename)

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f" Skipping corrupt fixture file: {filename} ({e})")
            continue

        fixtures = data.get("response", [])

        for fx in fixtures:
            fx_id = fx.get("fixture", {}).get("id")
            if fx_id and fx_id not in fixture_ids:
                fixture_ids.append(fx_id)
                if len(fixture_ids) >= limit:
                    print(f"Loaded {len(fixture_ids)} fixture IDs.")
                    return fixture_ids

    print(f"Loaded {len(fixture_ids)} fixture IDs.")
    return fixture_ids


def fetch_stats(fixture_id):
    url = f"https://v3.football.api-sports.io/fixtures/statistics?fixture={fixture_id}"

    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                return r.json()
            print(f" API returned status {r.status_code}, retrying...")
        except Exception as e:
            print(f" Error fetching fixture {fixture_id}: {e}")

        time.sleep(1)

    return None


def save_stats(fixture_id, data):
    output_file = os.path.join(RAW_STATS_PATH, f"stats_{fixture_id}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def main():
    fixture_ids = load_fixture_ids(limit=100)
    if not fixture_ids:
        print(" ERROR: No fixture IDs found.")
        return

    print("Starting downloads...\n")

    success = 0

    for fx_id in fixture_ids:
        print(f"Fetching stats for fixture {fx_id}...")

        data = fetch_stats(fx_id)
        if not data or "response" not in data:
            print(f" FAILED: fixture {fx_id}")
            continue

        save_stats(fx_id, data)

        size = os.path.getsize(os.path.join(RAW_STATS_PATH, f"stats_{fx_id}.json"))
        print(f" SAVED stats_{fx_id}.json ({size} bytes)\n")

        success += 1
        time.sleep(1)

    print("=== footy_oracle Test Downloader COMPLETE ===")
    print(f"Successfully downloaded {success}/100 stats files.")


if __name__ == "__main__":
    main()


