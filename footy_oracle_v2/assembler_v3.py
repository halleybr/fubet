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

def load_goals(row):
    season = str(row['season'])
    match_id = str(row['match_id'])

    # 2 possible filenames
    path1 = BASE / 'raw' / 'stats' / f'stats_{match_id}_{season}.json'
    path2 = BASE / 'raw' / 'stats' / f'{match_id}_{season}.json'

    stats_path = None

    if path1.exists():
        stats_path = path1
    elif path2.exists():
        stats_path = path2

    if stats_path:
        try:
            data = json.loads(stats_path.read_text())
            stats = data.get('statistics', {})
            return pd.Series({
                'goals_home': stats.get('goals', {}).get('home'),
                'goals_away': stats.get('goals', {}).get('away')
            })
        except:
            pass

    return pd.Series({'goals_home': None, 'goals_away': None})

goals_df = df.apply(load_goals, axis=1)
df = pd.concat([df, goals_df], axis=1)

df['btts'] = ((df['goals_home']>0) & (df['goals_away']>0)).astype(int)
df['over25'] = ((df['goals_home']+df['goals_away'])>2).astype(int)
df['corners_over95'] = (df['corners_total']>9).astype(int)
df['cards_over35'] = (df['cards_total']>3).astype(int)

OUT = BASE / 'derived' / 'training' / 'global_training_dataset.csv'
OUT.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(OUT, index=False)

print('DONE:', len(df), 'rows saved')
