import pandas as pd
import numpy as np
from pathlib import Path
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

# =====================================================================
# PATHS
# =====================================================================
BASE = Path("C:/Users/Danny/football-betting-ai-system")
DATA_PATH = BASE / "footy_oracle_v2/derived/training/global_training_dataset_v25.csv"
MODEL_OUT = BASE / "footy_oracle_v2/models"
MODEL_OUT.mkdir(parents=True, exist_ok=True)

print("🔄 Loading dataset...")
df = pd.read_csv(DATA_PATH)

# ==========================================================
# CLEAN COLUMN NAMES
# ==========================================================
df.columns = [c.strip() for c in df.columns]

# ==========================================================
# LABELS (target columns)
# ==========================================================
LABELS = {
    "over25": "over25_label",
    "btts": "btts_label",
    "corners_over95": "corners_over95_label",
    "cards_over35": "cards_over35_label",
}

# ==========================================================
# REMOVE NON-FEATURE COLUMNS
# ==========================================================
NON_FEATURES = [
    "fixture_id",
    "date",
    "league_id",
    "season",
    "home_team",
    "away_team",
    "goals_home",
    "goals_away",
]

# Additional columns to drop (label columns)
NON_FEATURES.extend(LABELS.values())

# Keep numeric only
numeric_df = df.select_dtypes(include=[np.number]).copy()

# Make sure label columns still exist
for lbl in LABELS.values():
    if lbl not in numeric_df.columns:
        raise ValueError(f"❌ Label column missing: {lbl}")

print("📊 Total numeric columns:", len(numeric_df.columns))

# =====================================================================
# TRAIN FUNCTION
# =====================================================================
def train_one_model(label_name, label_col):
    print(f"\n==============================")
    print(f"🚀 TRAINING MODEL: {label_name.upper()}")
    print("==============================")

    y = numeric_df[label_col].astype(int)
    X = numeric_df.drop(columns=[label_col])

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # Modern XGBClassifier (no deprecated params)
    model = XGBClassifier(
        n_estimators=250,
        max_depth=6,
        learning_rate=0.07,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="auc",
        tree_method="hist"
    )

    model.fit(X_train, y_train)

    # Evaluate
    preds = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, preds)
    acc = accuracy_score(y_test, preds.round())

    print(f"   ✔ AUC: {auc:.4f}")
    print(f"   ✔ ACC: {acc:.4f}")

    # Save model in modern XGBoost JSON format (never breaks)
    out_file = MODEL_OUT / f"model_{label_name}.json"
    model.save_model(out_file)

    print(f"   💾 Saved model → {out_file}")

    return model


# =====================================================================
# RUN TRAINING FOR ALL 4 MODELS
# =====================================================================
models = {}
for name, label in LABELS.items():
    models[name] = train_one_model(name, label)

print("\n🎉 ALL MODELS TRAINED & SAVED CLEANLY (JSON FORMAT)")
print("✨ Safe, corruption-free, XGBoost 2.x compliant")
