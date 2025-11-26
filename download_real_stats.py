import requests
import json
import pandas as pd
from pathlib import Path
import time

API_KEY = 'YOUR_API_KEY'
BASE_URL = 'https://v3.football.api-sports.io'

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')
fixtures_file = BASE / 'raw' / 'fixtures' / 'fixtures_index.csv'
fixtures = pd.read_csv(fixtures_file)

out_dir = BASE / 'raw' / 'stats_real'
out_dir.mkdir(parents=True, exist_ok=True)

headers = {
    'x-apisports-key': API_KEY
}

for _, row in fixtures.iterrows():
    fixture_id = int(row['match_id'])
    season = row['season']

    url = f'{BASE_URL}/fixtures?fixture={fixture_id}'
    stats_url = f'{BASE_URL}/fixtures/statistics?fixture={fixture_id}'

    r1 = requests.get(url, headers=headers)
    r2 = requests.get(stats_url, headers=headers)

    data = {
        'fixture': r1.json(),
        'statistics': r2.json()
    }

    path = out_dir / f'{fixture_id}_{season}.json'
    path.write_text(json.dumps(data, indent=2))

    time.sleep(0.12)  # rate limit protection

print('DONE: downloaded real stats')
