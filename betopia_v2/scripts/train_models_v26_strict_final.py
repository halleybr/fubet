import pandas as pd
import numpy as np
import json
import pickle
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, roc_auc_score

# ====================================================
# PATHS
# ====================================================
DATA_PATH = r"C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\derived\training\global_training_dataset_v26.csv"
OUT_DIR   = r"C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models"

# ====================================================
# LABELS
# ====================================================
TARGETS = {
    "over25": "over25_label",
    "btts": "btts_label",
    "corners_over95": "corners_over95_label",
    "cards_over35": "cards_over35_label",
}

# ====================================================
# LOAD DATA
# ====================================================
print("Loading V26 dataset…")
df = pd.read_csv(DATA_PATH)
print("Loaded:", df.shape)

# Ensure date exists
if "date" not in df.columns:
    raise ValueError("❌ Missing 'date' column in V26 dataset")

df["date"] = pd.to_datetime(df["date"], utc=True)

# Sort by date — STRICT NO-LEAK
df = df.sort_values("date").reset_index(drop=True)

# ====================================================
# FEATURE SELECTION (matched to your actual V26 columns)
# ====================================================
def get_strict_features(df):
    # Only rolling + avg + rate features from V26
    keep = [
        c for c in df.columns
        if (
            c.startswith("home_") or c.startswith("away_")
        ) and (
            "avg_" in c or
            "rate_" in c or
            "gf_avg" in c or
            "ga_avg" in c or
            "btts_rate" in c or
            "over25_rate" in c or
            "corners_for_avg" in c or
            "corners_against_avg" in c or
            "cards_for_avg" in c or
            "cards_against_avg" in c
        )
    ]

    # Remove leak columns if any slipped in
    leak_words = ["goals_", "corners_", "yellow", "red"]
    keep = [c for c in keep if not any(w in c.lower() for w in leak_words)]

    if not keep:
        raise ValueError("❌ No strict safe features found.")

    print("Using", len(keep), "strict safe features.")
    return keep

FEATURES = get_strict_features(df)

# Save feature list
with open(f"{OUT_DIR}/features_used_v26_strict.json", "w") as f:
    json.dump(FEATURES, f, indent=2)

# ====================================================
# CHRONOLOGICAL SPLIT
# ====================================================
split_idx = int(len(df) * 0.80)

train_df = df.iloc[:split_idx].copy()
test_df  = df.iloc[split_idx:].copy()

print("Train rows:", len(train_df))
print("Test rows: ", len(test_df))

# ====================================================
# TRAIN SINGLE MODEL
# ====================================================
def train_strict_model(name, target_col):

    print(f"\n=== MODEL: {name} ===")
    y_train = train_df[target_col].astype(int)
    y_test  = test_df[target_col].astype(int)

    X_train = train_df[FEATURES]
    X_test  = test_df[FEATURES]

    model = XGBClassifier(
        n_estimators=350,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        tree_method="hist",
        random_state=42,
    )

    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    probs = model.predict_proba(X_test)[:,1]

    acc = accuracy_score(y_test, preds)
    auc = roc_auc_score(y_test, probs)

    print("Accuracy:", round(acc, 4))
    print("AUC:", round(auc, 6))

    # Save model
    pkl_path  = f"{OUT_DIR}/model_{name}.pkl"
    json_path = f"{OUT_DIR}/model_{name}.json"

    with open(pkl_path, "wb") as f:
        pickle.dump(model, f)

    model.save_model(json_path)

    print("Saved:", pkl_path)
    print("Saved:", json_path)


# ====================================================
# TRAIN ALL MODELS
# ====================================================
for key, col in TARGETS.items():
    train_strict_model(key, col)

print("\n✔ STRICT NON-LEAKING MODELS TRAINED SUCCESSFULLY")
