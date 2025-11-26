import os
import json
import time
from pathlib import Path

import requests


def get_paths():
    scripts_dir = Path(__file__).resolve().parent
    root = scripts_dir.parent
    fixtures_dir = root / "raw" / "fixtures"
    stats_dir = root / "raw" / "stats_all"
    logs_dir = root / "logs"
    stats_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    return fixtures_dir, stats_dir, logs_dir


def load_fixture_ids(fixtures_dir: Path):
    fixture_ids = set()

    for path in fixtures_dir.glob("*.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[WARN] Could not read fixtures file {path}: {e}")
            continue

        # Handle API-Football format: {"response": [ { "fixture": { "id": ... }, ... }, ... ]}
        if isinstance(data, dict) and "response" in data:
            for item in data.get("response", []):
                try:
                    fixture = item.get("fixture", {})
                    fx_id = fixture.get("id")
                    if fx_id is not None:
                        fixture_ids.add(int(fx_id))
                except Exception:
                    continue
        # Handle raw list of fixtures if needed
        elif isinstance(data, list):
            for item in data:
                try:
                    fixture = item.get("fixture", {})
                    fx_id = fixture.get("id")
                    if fx_id is not None:
                        fixture_ids.add(int(fx_id))
                except Exception:
                    continue

    return sorted(fixture_ids)


def fetch_stats_for_fixture(api_key: str, fixture_id: int):
    base_url = "https://v3.football.api-sports.io"
    url = f"{base_url}/fixtures/statistics"
    headers = {"x-apisports-key": api_key}
    params = {"fixture": fixture_id}

    resp = requests.get(url, headers=headers, params=params, timeout=15)
    return resp


def main():
    api_key = os.getenv("FOOTBALL_API_KEY")
    if not api_key:
        print("[ERROR] FOOTBALL_API_KEY is not set in the environment.")
        return

    fixtures_dir, stats_dir, logs_dir = get_paths()

    print("=== footy_oracle V2 - Global Match Stats Ingestion ===")
    print(f"Fixtures directory: {fixtures_dir}")
    print(f"Stats output directory: {stats_dir}")

    fixture_ids = load_fixture_ids(fixtures_dir)
    print(f"Found {len(fixture_ids)} fixtures in raw fixtures files.")

    if not fixture_ids:
        print("[ERROR] No fixture IDs found. Make sure fixtures are downloaded first.")
        return

    # Filter out fixtures that already have stats saved
    todo_ids = []
    for fx_id in fixture_ids:
        out_path = stats_dir / f"stats_{fx_id}.json"
        if not out_path.exists():
            todo_ids.append(fx_id)

    print(f"{len(todo_ids)} fixtures to process (stats files missing).")

    base_url = "https://v3.football.api-sports.io"
    headers = {"x-apisports-key": api_key}

    processed = 0
    failed = 0

    for fx_id in todo_ids:
        out_path = stats_dir / f"stats_{fx_id}.json"
        if out_path.exists():
            continue

        try:
            url = f"{base_url}/fixtures/statistics"
            resp = requests.get(url, headers=headers, params={"fixture": fx_id}, timeout=20)
        except Exception as e:
            print(f"[ERROR] Request failed for fixture {fx_id}: {e}")
            failed += 1
            time.sleep(1.0)
            continue

        if resp.status_code == 200:
            try:
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(resp.text)
                processed += 1
                print(f"[OK] Saved {out_path.name} (fixture {fx_id})")
            except Exception as e:
                print(f"[ERROR] Could not save stats for fixture {fx_id}: {e}")
                failed += 1
        elif resp.status_code in (429, 430):
            print(f"[WARN] Rate limit hit for fixture {fx_id}. Sleeping 60 seconds...")
            time.sleep(60)
            continue
        else:
            print(f"[WARN] HTTP {resp.status_code} for fixture {fx_id}. Skipping.")
            failed += 1

        # Gentle throttle
        time.sleep(0.6)

    print("=== DONE: Match stats ingestion complete ===")
    print(f"Processed: {processed}")
    print(f"Failed:    {failed}")
    print("Stats saved under:", stats_dir)


if __name__ == "__main__":
    main()
