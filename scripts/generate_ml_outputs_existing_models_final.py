import json
from pathlib import Path
import pandas as pd
from smart_bets_ai.predict import SmartBetsPredictor
from golden_bets_ai.predictor import predict_golden_bets
from value_bets_ai.predictor import predict_value_bets

# Paths
RAW_FIXTURES_PATH = Path("C:/Users/Danny/football-betting-ai-system/betopia_v2/raw/historical_fixtures_30k.json")
ML_OUTPUTS_PATH = Path("C:/Users/Danny/football-betting-ai-system/backend/shared/ml_outputs")
ML_OUTPUTS_PATH.mkdir(parents=True, exist_ok=True)

# Load current 30k fixtures
with open(RAW_FIXTURES_PATH, "r", encoding="utf-8") as f:
    fixtures = json.load(f)

df_fixtures = pd.DataFrame(fixtures)
matches_list = df_fixtures.to_dict(orient='records')

# Smart Bets predictions
print("[INFO] Generating Smart Bets predictions...")
smart_bets_predictor = SmartBetsPredictor()
smart_bets_predictor.load_models()
smart_bets = smart_bets_predictor.predict_batch(matches_list)

# Golden Bets predictions
print("[INFO] Generating Golden Bets predictions...")
golden_bets = predict_golden_bets(matches_list)

# Value Bets predictions
print("[INFO] Generating Value Bets predictions...")
value_bets = predict_value_bets(matches_list)

# Live fixtures (last 100 matches)
live_fixtures = matches_list[-100:]

# P&L calculation
pnl = {
    "smart_bets": sum([b.get("profit",0) for b in smart_bets]),
    "golden_bets": sum([b.get("profit",0) for b in golden_bets]),
    "value_bets": sum([b.get("profit",0) for b in value_bets])
}

# Save outputs
with open(ML_OUTPUTS_PATH / "golden_bets.json", "w", encoding="utf-8") as f:
    json.dump(golden_bets, f, indent=2)

with open(ML_OUTPUTS_PATH / "value_bets.json", "w", encoding="utf-8") as f:
    json.dump(value_bets, f, indent=2)

with open(ML_OUTPUTS_PATH / "live_fixtures.json", "w", encoding="utf-8") as f:
    json.dump(live_fixtures, f, indent=2)

with open(ML_OUTPUTS_PATH / "pnl.json", "w", encoding="utf-8") as f:
    json.dump(pnl, f, indent=2)

print("[SUCCESS] ML outputs generated using existing models. Homepage should now be live!")
