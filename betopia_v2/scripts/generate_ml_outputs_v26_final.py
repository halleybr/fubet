import pandas as pd
import json
import joblib
import os
import numpy as np

MODELS_PATH = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models\footy_oracle_v2_models.pkl'
FEATURES_PATH = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models\features_used_v26_strict.json'
FIXTURES_FEATURES_PATH = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\derived\today\fixtures_today_features_v26.csv'
OUTPUT_DIR = r'C:\Users\Danny\Documents\GitHub\golden-footy_oracle\shared\ml_outputs'

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(FEATURES_PATH, 'r') as f:
    FEATURES = json.load(f)

models = joblib.load(MODELS_PATH)

df = pd.read_csv(FIXTURES_FEATURES_PATH)

df = df.replace([np.inf, -np.inf], np.nan).fillna(0)
X = df[FEATURES]

pred_over25 = models['over25'].predict_proba(X)[:, 1]
pred_btts = models['btts'].predict_proba(X)[:, 1]
pred_corners = models['corners_over95'].predict_proba(X)[:, 1]
pred_cards = models['cards_over35'].predict_proba(X)[:, 1]

df['pred_over25'] = pred_over25
df['pred_btts'] = pred_btts
df['pred_corners_over95'] = pred_corners
df['pred_cards_over35'] = pred_cards

predictions = df.to_dict(orient='records')

with open(os.path.join(OUTPUT_DIR, 'predictions.json'), 'w') as f:
    json.dump(predictions, f, indent=2)

golden = []
for _, row in df.iterrows():
    markets = {
        'over25': row['pred_over25'],
        'btts': row['pred_btts'],
        'corners_over95': row['pred_corners_over95'],
        'cards_over35': row['pred_cards_over35']
    }
    best_market = max(markets, key=markets.get)
    golden.append({
        'fixture_id': int(row['fixture_id']),
        'market': best_market,
        'probability': float(markets[best_market])
    })

with open(os.path.join(OUTPUT_DIR, 'golden_bets.json'), 'w') as f:
    json.dump(golden, f, indent=2)

value_bets = []
for _, row in df.iterrows():
    for market, model_prob in {
        'over25': row['pred_over25'],
        'btts': row['pred_btts'],
        'corners_over95': row['pred_corners_over95'],
        'cards_over35': row['pred_cards_over35']
    }.items():
        book_odds_col = f'book_{market}'
        if book_odds_col in df.columns and row[book_odds_col] > 1.01:
            implied = 1.0 / row[book_odds_col]
            if model_prob > implied:
                value_bets.append({
                    'fixture_id': int(row['fixture_id']),
                    'market': market,
                    'model_probability': float(model_prob),
                    'bookmaker_odds': float(row[book_odds_col]),
                    'value': float(model_prob - implied)
                })

with open(os.path.join(OUTPUT_DIR, 'value_bets.json'), 'w') as f:
    json.dump(value_bets, f, indent=2)

print('ML OUTPUTS GENERATED')
