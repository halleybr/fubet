import aiohttp, asyncio, json, os, csv, time
from datetime import datetime

API_KEY = "630aac264ef27676e498d4f4edc212e0"
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

FIXTURE_DIR = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\fixtures"
STATS_DIR   = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\stats"
LOG_PATH    = r"C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\logs\stats_log.csv"

os.makedirs(STATS_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

if not os.path.exists(LOG_PATH):
    with open(LOG_PATH, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["timestamp","fixture_id","status","file"])

# Collect fixture IDs from Phase 1
fixture_ids = set()
for file in os.listdir(FIXTURE_DIR):
    if file.endswith(".json"):
        with open(os.path.join(FIXTURE_DIR, file), "r", encoding="utf-8") as f:
            data = json.load(f)
            for item in data.get("response", []):
                fid = item.get("fixture", {}).get("id")
                if fid:
                    fixture_ids.add(fid)

# Skip fixtures already downloaded
downloaded_ids = {
    int(f.split("_")[1].split(".")[0])
    for f in os.listdir(STATS_DIR)
    if f.startswith("fixture_") and f.endswith(".json")
}

fixture_ids = [fid for fid in fixture_ids if fid not in downloaded_ids]
print(f"🔍 {len(fixture_ids)} fixtures left to download (skipping {len(downloaded_ids)} already done)")

async def fetch_json(session, url, params):
    await asyncio.sleep(0.6)  # ~100 requests per minute
    try:
        async with session.get(url, headers=HEADERS, params=params, timeout=30) as resp:
            if resp.status == 200:
                return await resp.json()
            elif resp.status == 429:
                print(f"⚠️ Rate limit hit for {params}, pausing 60s...")
                await asyncio.sleep(60)
                return await fetch_json(session, url, params)
            else:
                print(f"⚠️ {resp.status} for {params}")
    except Exception as e:
        print(f"❌ Error {params}: {e}")
    return None

async def download_stats(session, fixture_id):
    url = f"{BASE_URL}/fixtures/statistics"
    params = {"fixture": fixture_id}
    path = os.path.join(STATS_DIR, f"fixture_{fixture_id}.json")

    if os.path.exists(path):
        return  # skip duplicates

    data = await fetch_json(session, url, params)
    if not data:
        return
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ Stats saved for fixture {fixture_id}")

    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([datetime.now().isoformat(), fixture_id, "saved", path])

async def main():
    async with aiohttp.ClientSession() as session:
        for fid in fixture_ids:
            await download_stats(session, fid)
    print(f"\n🏁 Completed. Stats saved in {STATS_DIR}")

if __name__ == "__main__":
    asyncio.run(main())
