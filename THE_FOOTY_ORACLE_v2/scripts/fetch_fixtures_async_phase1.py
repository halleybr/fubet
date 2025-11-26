import aiohttp, asyncio, json, os, csv
from datetime import datetime
API_KEY = "630aac264ef27676e498d4f4edc212e0"
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}
RAW_FIXTURE_DIR = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\fixtures"
LOG_PATH = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\logs\fixtures_log.csv"
SEASONS = [2021, 2022, 2023, 2024]
MAX_CONCURRENT = 100
MAX_CALLS_PER_DAY = 150000
TARGET_LEAGUES = [39,40,41,42,179,180,181,182,140,141,135,136,61,62,78,79,94,95,88,89,218,219,307,308,197,198,106,107,207,208,144,145,113,114,103,104,244,245,330,331,267,268,214,215,269,270,283,284,237,238,332,333,235,236,233,234,71,262,239,264,282,286,94,169,292,130,272,318,276]
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
if not os.path.exists(LOG_PATH):
    with open(LOG_PATH, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["timestamp","league_id","season","status","file"])
semaphore = asyncio.Semaphore(MAX_CONCURRENT)
counter = 0
async def fetch_json(session, url, params):
    global counter
    async with semaphore:
        if counter >= MAX_CALLS_PER_DAY:
            return None
        counter += 1
        try:
            async with session.get(url, headers=HEADERS, params=params, timeout=30) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    print(f"⚠️ {resp.status} for {params}")
        except Exception as e:
            print(f"❌ Error {params}: {e}")
        return None
async def download_fixture_set(session, league_id, season):
    url = f"{BASE_URL}/fixtures"
    params = {"league": league_id, "season": season}
    data = await fetch_json(session, url, params)
    if not data:
        return
    path = os.path.join(RAW_FIXTURE_DIR, f"league_{league_id}_season_{season}.json")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ Saved fixtures {league_id}-{season}")
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.now().isoformat(), league_id, season, "saved", path])
async def main():
    async with aiohttp.ClientSession() as session:
        tasks = [asyncio.create_task(download_fixture_set(session, league, season))
                 for league in TARGET_LEAGUES for season in SEASONS]
        await asyncio.gather(*tasks)
    print(f"\n🏁 Completed {counter} calls total. Files in {RAW_FIXTURE_DIR}")
if __name__ == "__main__":
    asyncio.run(main())
