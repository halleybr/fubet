import json
import pandas as pd
import numpy as np
from pathlib import Path
import pickle
from datetime import datetime

# ============================================================
# PATHS
# ============================================================
BASE = Path("C:/Users/Danny/football-betting-ai-system")
DATA_PATH = BASE / "footy_oracle_v2/derived/training/global_training_dataset_v25.csv"
MODELS_PATH = BASE / "footy_oracle_v2/models"
OUTPUT_PATH = Path("C:/Users/Danny/Documents/GitHub/golden-footy_oracle/shared/ml_outputs")

OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

# ============================================================
# LOAD DATA
# ============================================================
df = pd.read_csv(DATA_PATH)

# Normalise date column name
if "fixture_date" in df.columns:
    df["fixture_date"] = df["fixture_date"].astype(str)
elif "date" in df.columns:
    df["fixture_date"] = df["date"].astype(str)
else:
    raise ValueError("❌ No fixture_date or date column found!")

today = datetime.now().strftime("%Y-%m-%d")

if (df["fixture_date"] == today).sum() > 0:
    df_today = df[df["fixture_date"] == today].copy()
else:
    df_today = df.tail(40).copy()

df_today = df_today.fillna(0)

# ============================================================
# LOAD MODELS — FIXED
# ============================================================
def load_xgb(path):
    model = pickle.load(open(path, "rb"))
    # ensure compatibility
    if hasattr(model, "use_label_encoder"):
        delattr(model, "use_label_encoder")
    return model

models = {
    "over25": load_xgb(MODELS_PATH / "model_goals_over25.pkl"),
    "btts": load_xgb(MODELS_PATH / "model_btts.pkl"),
    "corners": load_xgb(MODELS_PATH / "model_corners_over95.pkl"),
    "cards": load_xgb(MODELS_PATH / "model_cards_over35.pkl"),
}

# ============================================================
# SELECT FEATURES
# ============================================================
numeric_cols = df_today.select_dtypes(include=[np.number]).columns.tolist()
X = df_today[numeric_cols]

# ============================================================
# PREDICT — FIXED
# ============================================================
df_today["prob_over25"] = models["over25"].predict_proba(X)[:, 1]
df_today["prob_btts"] = models["btts"].predict_proba(X)[:, 1]
df_today["prob_corners"] = models["corners"].predict_proba(X)[:, 1]
df_today["prob_cards"] = models["cards"].predict_proba(X)[:, 1]

# ============================================================
# BUILD GOLDEN + VALUE BETS
# ============================================================
golden = []
value = []

for _, row in df_today.iterrows():
    fixture_id = int(row["fixture_id"])
    home = row["home_team"]
    away = row["away_team"]

    probs = {
        "over25": row["prob_over25"],
        "btts": row["prob_btts"],
        "corners": row["prob_corners"],
        "cards": row["prob_cards"],
    }

    best_market = max(probs, key=probs.get)
    best_prob = float(probs[best_market])

    golden.append({
        "fixture_id": fixture_id,
        "home": home,
        "away": away,
        "golden": best_market,
        "probability": round(best_prob, 4)
    })

    for m, p in probs.items():
        if p > 0.65:
            value.append({
                "fixture_id": fixture_id,
                "home": home,
                "away": away,
                "market": m,
                "probability": round(float(p), 4),
            })

golden_sorted = sorted(golden, key=lambda x: x["probability"], reverse=True)[:3]

# ============================================================
# FIXTURES OUTPUT
# ============================================================
fixtures_out = df_today[[
    "fixture_id", "home_team", "away_team", "league_id", "fixture_date"
]].rename(columns={
    "home_team": "home",
    "away_team": "away"
}).to_dict(orient="records")

# ============================================================
# SAVE FILES
# ============================================================
json.dump(fixtures_out, open(OUTPUT_PATH / "fixtures_today.json", "w"), indent=2)
json.dump(golden_sorted, open(OUTPUT_PATH / "golden_bets.json", "w"), indent=2)
json.dump(value, open(OUTPUT_PATH / "value_bets.json", "w"), indent=2)

print("✅ ML outputs saved →", OUTPUT_PATH)
