import os
import json
import time
import requests
from pathlib import Path

API_BASE = "https://v3.football.api-sports.io"
API_KEY = os.getenv("APIFOOTBALL_API_KEY")

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw" / "fixtures"
TODO_PATH = ROOT / "raw" / "fixtures_download_todo_toptiers.json"

LOG_PATH = ROOT / "raw" / "download_log_toptiers.txt"
RATE_LIMIT_SLEEP = 1.2  # seconds between calls


def log(msg):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)


def download_fixtures(league_id, season, out_file):
    headers = {"x-apisports-key": API_KEY}
    params = {"league": league_id, "season": season}

    url = f"{API_BASE}/fixtures"

    try:
        res = requests.get(url, headers=headers, params=params, timeout=60)
        res.raise_for_status()
        data = res.json()

        out_file.parent.mkdir(parents=True, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        count = len(data.get("response", []))
        return True, count
    except Exception as e:
        return False, str(e)


def main():
    if not API_KEY:
        print("❌ APIFOOTBALL_API_KEY not set")
        return

    if not TODO_PATH.exists():
        print(f"❌ TODO file missing: {TODO_PATH}")
        return

    with open(TODO_PATH, "r", encoding="utf-8") as f:
        todo = json.load(f)

    total = len(todo)
    log(f"=== STARTING DOWNLOAD OF {total} LEAGUE-SEASON FILES ===")

    for i, item in enumerate(todo, start=1):
        league_id = str(item["league_id"])
        league_name = item["league_name"]
        country = item["country"]
        season = str(item["season"])

        out_file = RAW_DIR / f"fixtures_{league_id}_{season}.json"

        if out_file.exists():
            log(f"[{i}/{total}] SKIP {country} - {league_name} ({league_id}) {season} — already exists")
            continue

        log(f"[{i}/{total}] Downloading: {country} - {league_name} ({league_id}) {season}")

        ok, result = download_fixtures(league_id, season, out_file)

        if ok:
            log(f"    ✔ Saved {result} fixtures → {out_file.name}")
        else:
            log(f"    ❌ ERROR: {result}")

        time.sleep(RATE_LIMIT_SLEEP)

    log("=== ALL DOWNLOAD ATTEMPTS COMPLETE ===")


if __name__ == "__main__":
    main()
