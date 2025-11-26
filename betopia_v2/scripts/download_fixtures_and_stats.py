import os
import json
import time
import requests
from pathlib import Path

API_BASE = "https://v3.football.api-sports.io"
API_KEY = os.getenv("APIFOOTBALL_API_KEY")

ROOT = Path(__file__).resolve().parents[1]
FIX_DIR = ROOT / "raw" / "fixtures"
STAT_DIR = ROOT / "raw" / "stats"
TODO_PATH = ROOT / "raw" / "fixtures_download_todo_toptiers.json"
LOG_PATH = ROOT / "raw" / "download_log_combined.txt"

RATE_LIMIT = 1.2  # seconds between API calls


def log(msg):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)


def api_get(endpoint, params):
    headers = {"x-apisports-key": API_KEY}
    url = f"{API_BASE}/{endpoint}"
    try:
        r = requests.get(url, headers=headers, params=params, timeout=60)
        r.raise_for_status()
        return True, r.json()
    except Exception as e:
        return False, str(e)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def download_fixtures(league_id, season, out):
    ok, data = api_get("fixtures", {"league": league_id, "season": season})
    if not ok:
        return False, data
    save_json(out, data)
    return True, len(data.get("response", []))


def download_stats(league_id, season, out):
    ok, data = api_get("fixtures/statistics", {"league": league_id, "season": season})
    if not ok:
        return False, data
    save_json(out, data)
    return True, len(data.get("response", []))


def main():
    if not API_KEY:
        print("❌ APIFOOTBALL_API_KEY not set.")
        return

    if not TODO_PATH.exists():
        print(f"❌ Missing TODO file: {TODO_PATH}")
        return

    with open(TODO_PATH, "r", encoding="utf-8") as f:
        todo = json.load(f)

    total = len(todo)
    log(f"=== STARTING FULL DOWNLOAD OF {total} LEAGUE-SEASON ITEMS ===")

    for idx, item in enumerate(todo, start=1):
        league_id = str(item["league_id"])
        league_name = item["league_name"]
        country = item["country"]
        season = str(item["season"])

        fix_path = FIX_DIR / f"fixtures_{league_id}_{season}.json"
        stat_path = STAT_DIR / f"stats_{league_id}_{season}.json"

        log(f"[{idx}/{total}] {country} - {league_name} ({league_id}) {season}")

        # FIXTURES
        if fix_path.exists():
            log("    ✔ Fixtures already exist — skipping")
        else:
            ok, result = download_fixtures(league_id, season, fix_path)
            if ok:
                log(f"    ✔ Saved {result} fixtures → {fix_path.name}")
            else:
                log(f"    ❌ Fixtures error: {result}")
            time.sleep(RATE_LIMIT)

        # STATS
        if stat_path.exists():
            log("    ✔ Stats already exist — skipping")
        else:
            ok, result = download_stats(league_id, season, stat_path)
            if ok:
                log(f"    ✔ Saved {result} stats → {stat_path.name}")
            else:
                log(f"    ❌ Stats error: {result}")
            time.sleep(RATE_LIMIT)

    log("=== FULL DOWNLOAD COMPLETE ===")


if __name__ == "__main__":
    main()
