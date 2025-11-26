import os, json, time, random
import requests

API_KEY = os.getenv("APIFOOTBALL_KEY", "630aac264ef27676e498d4f4edc212e0")
BASE_URL = "https://v3.football.api-sports.io"
ENDPOINT = "/fixtures/statistics"

MISSING_IDS_PATH = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\missing_stats_ids.txt"
STATS_DIR = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\stats"
FAILED_PATH = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\failed_stats_ids.txt"

os.makedirs(STATS_DIR, exist_ok=True)

headers = {
    "x-apisports-key": API_KEY
}

def already_downloaded(fixture_id: str) -> bool:
    return os.path.exists(os.path.join(STATS_DIR, f"fixture_{fixture_id}.json"))

def fetch_one(fixture_id: str, max_retries: int = 6):
    url = BASE_URL + ENDPOINT
    params = {"fixture": fixture_id}

    for attempt in range(1, max_retries + 1):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=30)

            # Rate limit / temporary errors
            if r.status_code in (429, 500, 502, 503, 504):
                sleep_s = min(60, 2 ** attempt) + random.uniform(0, 1.5)
                print(f"⏳ {r.status_code} for {fixture_id} — retry {attempt}/{max_retries} in {sleep_s:.1f}s")
                time.sleep(sleep_s)
                continue

            r.raise_for_status()
            data = r.json()

            out_path = os.path.join(STATS_DIR, f"fixture_{fixture_id}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)

            return True

        except Exception as e:
            sleep_s = min(30, 1.5 * attempt) + random.uniform(0, 1.0)
            print(f"⚠️ Error for {fixture_id} — retry {attempt}/{max_retries}: {e}")
            time.sleep(sleep_s)

    return False

def main():
    with open(MISSING_IDS_PATH, "r", encoding="utf-8") as f:
        ids = [line.strip() for line in f if line.strip()]

    total = len(ids)
    print(f"🚀 Missing fixtures to fetch: {total}")

    failed = 0
    done = 0

    for i, fixture_id in enumerate(ids, start=1):
        if already_downloaded(fixture_id):
            continue

        ok = fetch_one(fixture_id)
        done += 1

        if not ok:
            failed += 1
            with open(FAILED_PATH, "a", encoding="utf-8") as ff:
                ff.write(fixture_id + "\n")

        if done % 50 == 0:
            print(f"✅ Progress: {i}/{total} (attempted {done}, failed {failed})")

        # polite pacing to avoid bans
        time.sleep(1.1)

    print("🏁 Finished.")
    print(f"Attempted: {done}")
    print(f"Failed: {failed}")
    if failed:
        print(f"Failed IDs saved to: {FAILED_PATH}")

if __name__ == "__main__":
    main()
