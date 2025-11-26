# STATUS: NEW — 2025-11-22
# PURPOSE:
# - Fetch pre-match odds for ALL fixtures today from API-Football
# - Select BEST (highest) price per market per fixture
# - Cache to odds_today.json (Flashscore mode)
#
# Markets (CONFIRMED):
# - over25 -> bet.id 5 (O/U) value "2.5" + "Over"
# - btts -> bet.id 8 (BTTS) value "Yes"
# - corners_over95 -> bet.id 11 (Corners Total) value "9.5" + "Over"
# - cards_over35 -> bet.id 13 (Cards Total) value "3.5" + "Over"

import json
import time
import requests
from pathlib import Path
from datetime import datetime, timezone

API_KEY = "630aac264ef27676e498d4f4edc212e0"
BASE_URL = "https://v3.football.api-sports.io"

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "derived" / "predictions" / "odds_today.json"

HEADERS = {
    "x-apisports-key": API_KEY,
    "x-apisports-host": "v3.football.api-sports.io"
}

MARKET_MAP = {
    "over25": {
        "bet_id": 5,
        "pick_contains": "Over",
        "value_contains": "2.5"
    },
    "btts": {
        "bet_id": 8,
        "pick_contains": "Yes",
        "value_contains": None
    },
    "corners_over95": {
        "bet_id": 11,
        "pick_contains": "Over",
        "value_contains": "9.5"
    },
    "cards_over35": {
        "bet_id": 13,
        "pick_contains": "Over",
        "value_contains": "3.5"
    }
}

def fetch_odds_page(date_str, page=1):
    url = f"{BASE_URL}/odds"
    params = {
        "date": date_str,
        "page": page
    }
    r = requests.get(url, headers=HEADERS, params=params, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"❌ Odds API Error {r.status_code}: {r.text}")
    return r.json()

def parse_best_odds(response_items):
    """
    Output format:
    odds_map[fixture_id][market_key] = {
        "odds": float,
        "bookmaker": str,
        "bookmaker_id": int
    }
    """
    odds_map = {}

    for item in response_items:
        fixture = item.get("fixture", {})
        fid = fixture.get("id")
        if not fid:
            continue

        if fid not in odds_map:
            odds_map[fid] = {}

        bookmakers = item.get("bookmakers", []) or []

        for bm in bookmakers:
            bm_id = bm.get("id")
            bm_name = bm.get("name")

            bets = bm.get("bets", []) or []
            for bet in bets:
                bet_id = bet.get("id")
                values = bet.get("values", []) or []

                for market_key, cfg in MARKET_MAP.items():
                    if bet_id != cfg["bet_id"]:
                        continue

                    for v in values:
                        pick = str(v.get("value", ""))
                        odd_str = v.get("odd")
                        if odd_str is None:
                            continue

                        # Filter by pick/value requirements
                        if cfg["pick_contains"] and cfg["pick_contains"] not in pick:
                            continue
                        if cfg["value_contains"] and cfg["value_contains"] not in pick:
                            continue

                        try:
                            odd_val = float(odd_str)
                        except:
                            continue

                        existing = odds_map[fid].get(market_key)
                        if existing is None or odd_val > existing["odds"]:
                            odds_map[fid][market_key] = {
                                "odds": odd_val,
                                "bookmaker": bm_name,
                                "bookmaker_id": bm_id
                            }

    return odds_map

def main():
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print("Fetching ODDS for:", today_str)

    all_items = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        data = fetch_odds_page(today_str, page=page)

        paging = data.get("paging", {}) or {}
        total_pages = int(paging.get("total", 1))
        current_page = int(paging.get("current", page))

        items = data.get("response", []) or []
        all_items.extend(items)

        print(f"Odds page {current_page}/{total_pages} → items: {len(items)}")

        page += 1
        time.sleep(0.3)  # gentle spacing

    print("Total odds response items:", len(all_items))

    odds_map = parse_best_odds(all_items)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({
        "date": today_str,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "odds_time_utc": "05:00",
        "markets": list(MARKET_MAP.keys()),
        "odds": odds_map
    }, indent=2), encoding="utf8")

    print("Saved odds cache:", OUT_PATH)
    print("Fixtures with any odds:", len(odds_map))

if __name__ == "__main__":
    main()
