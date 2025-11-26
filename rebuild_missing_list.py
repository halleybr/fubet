import pandas as pd

fixtures_path = r'C:\Users\Danny\football-betting-ai-system\betopia_v2\raw\fixtures\fixtures_index.csv'
stats_dir = r'C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\stats'
output_path = r'C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\missing_stats_ids.txt'

df = pd.read_csv(fixtures_path)
fixture_ids = set(df['match_id'].astype(str))

import os
downloaded_ids = set()
for filename in os.listdir(stats_dir):
    if filename.startswith('fixture_') and filename.endswith('.json'):
        fid = filename.replace('fixture_','').replace('.json','')
        downloaded_ids.add(fid)

missing = sorted(fixture_ids - downloaded_ids)

with open(output_path, 'w', encoding='utf-8') as f:
    for mid in missing:
        f.write(mid + '\n')

print(f'Fixtures total: {len(fixture_ids)}')
print(f'Stats downloaded: {len(downloaded_ids)}')
print(f'Missing stats: {len(missing)}')
