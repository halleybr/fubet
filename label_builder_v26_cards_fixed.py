import pandas as pd

path = r'C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\training_v26_clean\global_training_dataset_v26.csv'
df = pd.read_csv(path)

h_y = df['home_yellow_cards_avg_5']
h_r = df['home_red_cards_avg_5']
a_y = df['away_yellow_cards_avg_5']
a_r = df['away_red_cards_avg_5']

df['cards_home_total'] = h_y + (2 * h_r)
df['cards_away_total'] = a_y + (2 * a_r)

df['cards_over35_label'] = ((df['cards_home_total'] + df['cards_away_total']) >= 4).astype(int)

df.to_csv(path, index=False)
print('ROLLING_CARDS_FIXED')
