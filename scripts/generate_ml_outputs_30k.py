import os
import json
import pandas as pd
from pathlib import Path
from smart_bets_ai.train import train_models, predict_all_markets

# Paths
RAW_FIXTURES_PATH = Path("C:/Users/Danny/football-betting-ai-system/betopia_v2/raw/historical_fixtures_30k.json")
ML_OUTPUTS_PATH = Path("C:/Users/Danny/football-betting-ai-system/backend/shared/ml_outputs")
ML_OUTPUTS_PATH.mkdir(parents=True, exist_ok=True)

# Load current 30k fixtures
with open(RAW_FIXTURES_PATH, "r", encoding="utf-8") as f:
    fixtures = json.load(f)

df_fixtures = pd.DataFrame(fixtures)

# Train AI models
print("[INFO] Training AI models on 30k fixtures...")
models = train_models(df_fixtures)

# Generate predictions
print("[INFO] Generating predictions for all markets...")
predictions = predict_all_markets(models, df_fixtures)

# Save JSON outputs
print("[INFO] Writing ML outputs to backend/shared/ml_outputs ...")
with open(ML_OUTPUTS_PATH / "golden_bets.json", "w", encoding="utf-8") as f:
    json.dump(predictions['golden_bets'], f, indent=2)

with open(ML_OUTPUTS_PATH / "value_bets.json", "w", encoding="utf-8") as f:
    json.dump(predictions['value_bets'], f, indent=2)

with open(ML_OUTPUTS_PATH / "live_fixtures.json", "w", encoding="utf-8") as f:
    json.dump(predictions['live_fixtures'], f, indent=2)

with open(ML_OUTPUTS_PATH / "pnl.json", "w", encoding="utf-8") as f:
    json.dump(predictions['pnl'], f, indent=2)

print("[SUCCESS] ML outputs generated and saved. Betopia should now be live!")
