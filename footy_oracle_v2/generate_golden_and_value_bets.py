import json
from pathlib import Path

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')
PRED_FILE = BASE / 'derived' / 'ml_outputs' / 'predictions.json'

preds = json.loads(PRED_FILE.read_text())

# ---- Golden Bet Logic ----
golden = []
for p in preds:
    markets = {
        'over25': p['prob_over25'],
        'btts': p['prob_btts'],
        'corners': p['prob_corners'],
        'cards': p['prob_cards']
    }
    top_market = max(markets, key=markets.get)
    golden.append({
        'match_id': p['match_id'],
        'league': p['league'],
        'season': p['season'],
        'market': top_market,
        'probability': markets[top_market]
    })

# ---- Value Bet Logic (probability > 0.65) ----
value = []
for p in preds:
    for m in ['prob_over25','prob_btts','prob_corners','prob_cards']:
        if p[m] > 0.65:
            value.append({
                'match_id': p['match_id'],
                'league': p['league'],
                'season': p['season'],
                'market': m.replace('prob_', ''),
                'probability': p[m]
            })

OUT = BASE / 'derived' / 'ml_outputs'
OUT.mkdir(parents=True, exist_ok=True)

with open(OUT / 'golden_bets.json', 'w') as f:
    json.dump(golden, f, indent=2)

with open(OUT / 'value_bets.json', 'w') as f:
    json.dump(value, f, indent=2)

print('DONE: golden_bets.json + value_bets.json written')
