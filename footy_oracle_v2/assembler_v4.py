import os
import json
import pandas as pd
from pathlib import Path

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')

fixtures = pd.read_csv(BASE / 'raw' / 'fixtures' / 'fixtures_index.csv')
cards = pd.read_csv(BASE / 'derived' / 'cards' / 'cards_dataset.csv')
corners = pd.read_csv(BASE / 'derived' / 'corners' / 'corners_dataset.csv')

df = fixtures.merge(cards, on=['match_id','league','season'], how='left')
df = df.merge(corners, on=['match_id','league','season'], how='left')

stats_dir = BASE / 'raw' / 'stats'

stat_map = {}

for file in os.listdir(stats_dir):
    if not file.endswith('.json'):
        continue

    name = file.replace('.json','')
    parts = name.split('_')

    if len(parts) != 2:
        continue

    match_id, season = parts
    try:
        data = json.loads((stats_dir / file).read_text())
        stats = data.get('statistics',{}).get('goals',{})
        stat_map[(match_id, season)] = {
            'goals_home': stats.get('home'),
            'goals_away': stats.get('away')
        }
    except:
        pass

goal_df = pd.DataFrame([
    {'match_id': mid, 'season': sea, **vals}
    for (mid, sea), vals in stat_map.items()
])

df['match_id'] = df['match_id'].astype(str)
df['season'] = df['season'].astype(str)

df = df.merge(goal_df, on=['match_id','season'], how='left')

df['btts'] = ((df['goals_home']>0) & (df['goals_away']>0)).astype(int)
df['over25'] = ((df['goals_home']+df['goals_away'])>2).astype(int)
df['corners_over95'] = (df['corners_total']>9).astype(int)
df['cards_over35'] = (df['cards_total']>3).astype(int)

OUT = BASE / 'derived' / 'training' / 'global_training_dataset.csv'
OUT.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(OUT, index=False)

print('DONE:', len(df), 'rows saved FAST')
