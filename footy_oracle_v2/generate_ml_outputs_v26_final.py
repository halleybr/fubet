import json
import pandas as pd
from pathlib import Path
import joblib
import numpy as np
import warnings

warnings.filterwarnings('ignore')

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')

DATAFILE = BASE / 'derived' / 'training' / 'global_training_dataset.csv'
df = pd.read_csv(DATAFILE, low_memory=False).fillna(0)

FEATURES = [
    col for col in df.columns
    if col not in [
        'match_id','league','season',
        'goals_home','goals_away',
        'btts','over25',
        'corners_over95','cards_over35'
    ]
]

models = {
    'over25': joblib.load(BASE / 'models' / 'over25.pkl'),
    'btts': joblib.load(BASE / 'models' / 'btts.pkl'),
    'corners_over95': joblib.load(BASE / 'models' / 'corners_over95.pkl'),
    'cards_over35': joblib.load(BASE / 'models' / 'cards_over35.pkl'),
}

X = df[FEATURES].to_numpy(dtype=float)

def safe_vector_proba(model, X):
    P = model.predict_proba(X)
    if P.shape[1] == 1:
        return P[:,0]
    return P[:,1]

pred_over25   = safe_vector_proba(models['over25'], X)
pred_btts     = safe_vector_proba(models['btts'], X)
pred_corners  = safe_vector_proba(models['corners_over95'], X)
pred_cards    = safe_vector_proba(models['cards_over35'], X)

output = []

for i in range(len(df)):
    output.append({
        'match_id':   int(df.iloc[i]['match_id']),
        'league':     str(df.iloc[i]['league']),
        'season':     str(df.iloc[i]['season']),
        'prob_over25':   float(pred_over25[i]),
        'prob_btts':     float(pred_btts[i]),
        'prob_corners':  float(pred_corners[i]),
        'prob_cards':    float(pred_cards[i]),
    })

OUT = BASE / 'derived' / 'ml_outputs'
OUT.mkdir(exist_ok=True, parents=True)

with open(OUT / 'predictions.json', 'w') as f:
    json.dump(output, f, indent=2)

print('DONE: predictions.json written')
