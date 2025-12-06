import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any

import requests
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"

RAW_ROOT = Path(r"C:\Users\Danny\FootballData\master_data")
FIXTURES_ROOT = RAW_ROOT / "fixtures"
STATS_ROOT = RAW_ROOT / "stats"
EVENTS_ROOT = RAW_ROOT / "events"

API_BASE = "https://v3.football.api-sports.io"
API_KEY = os.getenv("API_FOOTBALL_KEY")

def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)

def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_headers() -> Dict[str, str]:
    if not API_KEY:
        raise RuntimeError("API_FOOTBALL_KEY not set")
    return {"x-apisports-key": API_KEY, "Accept": "application/json"}

def api_get(endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
    url = f"{API_BASE}{endpoint}"
    for attempt in range(3):
        r = requests.get(url, headers=get_headers(), params=params, timeout=30)
        if r.status_code == 200:
            return r.json()
        print(f"[WARN] API {endpoint} failed ({r.status_code}), attempt {attempt+1}/3")
        time.sleep(1.2)
    r.raise_for_status()
    return {}

def fetch_fixtures_for_league(season: int, league_id: int) -> List[Dict[str, Any]]:
    fixtures = []
    page = 1
    while True:
        data = api_get("/fixtures", {"season": season, "league": league_id, "page": page})
        resp = data.get("response", [])
        if not resp:
            break
        fixtures.extend(resp)
        pg = data.get("paging", {})
        if pg.get("current", page) >= pg.get("total", page):
            break
        page += 1
        time.sleep(0.2)
    return fixtures

def extract_fixture_rows(fixtures, season, league_id):
    rows = []
    for fx in fixtures:
        fixture = fx.get("fixture", {})
        league = fx.get("league", {})
        teams = fx.get("teams", {})
        goals = fx.get("goals", {})
        rows.append({
            "match_id": fixture.get("id"),
            "date": fixture.get("date"),
            "timestamp": fixture.get("timestamp"),
            "status_short": fixture.get("status", {}).get("short"),
            "league_id": league.get("id", league_id),
            "league_name": league.get("name"),
            "country": league.get("country"),
            "season": league.get("season", season),
            "home_team_id": teams.get("home", {}).get("id"),
            "home_team_name": teams.get("home", {}).get("name"),
            "away_team_id": teams.get("away", {}).get("id"),
            "away_team_name": teams.get("away", {}).get("name"),
            "goals_home": goals.get("home"),
            "goals_away": goals.get("away"),
        })
    return rows

def save_fixtures_csv(season, league_id, rows):
    if not rows:
        return []
    df = pd.DataFrame(rows)
    out = FIXTURES_ROOT / str(season)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{league_id}.csv"
    df.to_csv(path, index=False)
    return df["match_id"].dropna().astype(int).tolist()

def save_stats(season, league_id, match_id):
    out = STATS_ROOT / str(season) / str(league_id)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{match_id}.json"
    if path.exists(): return
    data = api_get("/fixtures/statistics", {"fixture": match_id})
    save_json(path, data)
    time.sleep(0.2)

def save_events(season, league_id, match_id):
    out = EVENTS_ROOT / str(season) / str(league_id)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{match_id}.json"
    if path.exists(): return
    data = api_get("/fixtures/events", {"fixture": match_id})
    save_json(path, data)
    time.sleep(0.2)

def load_season_leagues(season):
    j = load_json(CONFIG_DIR / f"leagues_{season}.json")
    return [int(x) for x in j.get("leagues", [])]

def choose_batch():
    seasons = load_json(CONFIG_DIR / "historical_seasons.json")
    progress = load_json(CONFIG_DIR / "progress_historical.json")

    order = seasons["seasons_order"]
    limit = seasons["leagues_per_day"]
    season = progress["current_season"]

    completed = progress["completed"].get(str(season), [])
    all_leagues = load_season_leagues(season)
    remaining = [l for l in all_leagues if l not in completed]

    if not remaining:
        idx = order.index(season)
        if idx + 1 < len(order):
            progress["current_season"] = order[idx + 1]
            save_json(CONFIG_DIR / "progress_historical.json", progress)
            return {"season": order[idx + 1], "leagues": [], "progress": progress}
        return {"season": season, "leagues": [], "progress": progress}

    return {"season": season, "leagues": remaining[:limit], "progress": progress}

def update_progress(progress, season, leagues):
    done = set(progress["completed"].get(str(season), []))
    for lg in leagues: done.add(int(lg))
    progress["completed"][str(season)] = sorted(done)
    progress["last_run_utc"] = pd.Timestamp.utcnow().isoformat()
    save_json(CONFIG_DIR / "progress_historical.json", progress)

def run():
    print("[START] HISTORICAL")
    plan = choose_batch()
    season = plan["season"]
    leagues = plan["leagues"]
    progress = plan["progress"]

    if not leagues:
        print("[END] Nothing to fetch")
        return

    finished = []

    for league_id in leagues:
        print(f"\n[LEAGUE] {league_id} ({season})")
        fixtures = fetch_fixtures_for_league(season, league_id)
        rows = extract_fixture_rows(fixtures, season, league_id)
        match_ids = save_fixtures_csv(season, league_id, rows)
        print(f"[INFO] Fixtures: {len(match_ids)}")

        for i, mid in enumerate(match_ids, 1):
            save_stats(season, league_id, mid)
            save_events(season, league_id, mid)
            if i % 50 == 0:
                print(f"[INFO] {i}/{len(match_ids)}")

        finished.append(league_id)

    update_progress(progress, season, finished)
    print(f"\n[SUMMARY] {finished}")
    print("[END] HISTORICAL")

if __name__ == "__main__":
    run()
