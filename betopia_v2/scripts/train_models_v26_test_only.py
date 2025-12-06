import pandas as pd
import json
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.ensemble import RandomForestClassifier

BASE = Path(r"C:\Users\Danny\football-betting-ai-system")

DATASET = BASE / "betopia_v2" / "derived" / "training_v26_clean" / "global_training_dataset_v26.csv"
FEATURES_LIST = BASE / "betopia_v2" / "models" / "features_used_v26_strict.json"
TEMP_MODEL_OUT = BASE / "betopia_v2" / "models" / "TEMP_betopia_v2_models_TEST.pkl"

print("=== TEST TRAIN (SMALL SAMPLE) — CORRECT LABELS ===")
print(f"DATASET: {DATASET}")

df = pd.read_csv(DATASET)

# Sample 15,000 rows for safe testing
df = df.sample(n=15000, random_state=42).reset_index(drop=True)
print(f"Sample size: {df.shape}")

with open(FEATURES_LIST, "r") as f:
    features = json.load(f)

# Your actual label names:
markets = {
    "over25": "over25_label",
    "btts": "btts_label",
    "corners_over95": "corners_over95_label",
    "cards_over35": "cards_over35_label"
}

models = {}

for mkt, label_col in markets.items():
    print(f"\n=== Training {mkt} ===")

    if label_col not in df.columns:
        print(f"❌ Missing label {label_col}, skipping.")
        continue

    X = df[features]
    y = df[label_col]

    # Fill any NaN values
    X = X.fillna(0)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=10,
        random_state=42
    )

    clf.fit(X_train, y_train)

    preds = clf.predict(X_test)
    probs = clf.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, preds)

    try:
        auc = roc_auc_score(y_test, probs)
    except:
        auc = None

    print(f"Accuracy: {acc:.4f}")
    print(f"AUC: {auc}")

    models[mkt] = clf

joblib.dump(models, TEMP_MODEL_OUT)

print("\n✔ TEMP MODEL SAVED (REAL BABIES SAFE)")
print("=== TEST TRAIN COMPLETE ===")
