import os
import requests
import time

API_KEY = os.getenv("API_FOOTBALL_KEY")
if not API_KEY:
    raise RuntimeError("Missing API_FOOTBALL_KEY")

HEADERS = {"x-apisports-key": API_KEY}
BASE_URL = "https://v3.football.api-sports.io"

TEST_LEAGUES = [39,140,135,78,61,253,71,94,203,179]
SEASONS = list(range(2010, 2026))

def test(league, season):
    url = f"{BASE_URL}/fixtures"
    params = {"league": league, "season": season, "page": 1}
    while True:
        r = requests.get(url, headers=HEADERS, params=params)
        if r.status_code == 429:
            print("429 – sleeping…")
            time.sleep(30)
            continue
        if not r.ok:
            print(f"ERR {league}/{season}: {r.status_code}")
            return None
        return len(r.json().get("response", []))

def main():
    print("=== QUICK COVERAGE CHECK ===")
    for league in TEST_LEAGUES:
        print(f"\n--- LEAGUE {league} ---")
        for season in SEASONS:
            count = test(league, season)
            if count is None:
                print(f"  {season}: ERROR")
            elif count == 0:
                print(f"  {season}: empty")
            else:
                print(f"  {season}: {count} fixtures")
            time.sleep(1)

if __name__ == "__main__":
    main()
