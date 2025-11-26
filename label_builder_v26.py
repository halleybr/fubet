import pandas as pd

path = r'C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\training_v26_clean\global_training_dataset_v26.csv'

df = pd.read_csv(path)

df['over25_label'] = ((df['goals_home'] + df['goals_away']) >= 3).astype(int)
df['btts_label'] = ((df['goals_home'] > 0) & (df['goals_away'] > 0)).astype(int)
df['corners_over95_label'] = ((df['home_corners'] + df['away_corners']) >= 10).astype(int)

df['cards_home_total'] = df['home_yellow'] + df['home_red'] * 2
df['cards_away_total'] = df['away_yellow'] + df['away_red'] * 2
df['cards_over35_label'] = ((df['cards_home_total'] + df['cards_away_total']) >= 4).astype(int)

df.to_csv(path, index=False)
print('LABELS_BUILT')
