import sys
from pathlib import Path

# Ensure project root is in sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

"""
Smart Bets AI - Train All Models (SKLearn Only)
"""

import json
import pickle
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score
from sklearn.ensemble import RandomForestClassifier

from smart_bets_ai.dummy_model import DummyModel

BASE = Path(__file__).resolve().parents[1]
DATA_FILE = BASE / "data" / "merged_training_data.json"
MODEL_OUT = BASE / "smart_bets_ai" / "models" / "trained_models.pkl"

FEATURE_COLS = [
    "home_goals",
    "away_goals",
    "shots_home",
    "shots_away",
    "shots_total_home",
    "shots_total_away",
    "corners_home",
    "corners_away",
    "yellow_cards_home",
    "yellow_cards_away",
]

LABELS = {
    "goals": "label_over25_goals",
    "btts": "label_btts",
    "corners": "label_over95_corners",
    "cards": "label_over35_cards",
}

def load_data():
    print(f"Loading: {DATA_FILE}")
    with open(DATA_FILE, "r") as f:
        raw = json.load(f)
    if isinstance(raw, dict) and "matches" in raw:
        print("Detected dataset structure: { 'matches': [...] }")
        return raw["matches"]
    return raw

def rf_model():
    return RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        min_samples_split=8,
        min_samples_leaf=3,
        random_state=42
    )

def train_model(X, y):
    X = np.array(X)
    y = np.array(y)

    classes = set(y)
    if len(classes) == 1:
        only_class = list(classes)[0]
        print(f"   Only one class present ({only_class}). Using dummy model.")
        return DummyModel(only_class)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    model = rf_model()
    model.fit(X_train, y_train)

    preds = model.predict_proba(X_test)[:, 1]

    print("  Accuracy:", round(accuracy_score(y_test, preds > 0.5), 4))
    print("  LogLoss:", round(log_loss(y_test, preds), 4))
    print("  AUC:", round(roc_auc_score(y_test, preds), 4))

    return model

if __name__ == "__main__":
    matches = load_data()
    print("\nPreparing dataset...")

    X = []
    Y = {key: [] for key in LABELS}

    for m in matches:
        row = [m[col] for col in FEATURE_COLS]
        X.append(row)
        for key, label in LABELS.items():
            Y[key].append(m[label])

    print(f"Total matches: {len(X)}")

    trained = {"feature_columns": FEATURE_COLS}

    for key in LABELS:
        print(f"\nTraining {key.upper()} model...")
        trained[key] = train_model(X, Y[key])

    print("\nSaving models...")
    with open(MODEL_OUT, "wb") as f:
        pickle.dump(trained, f)

    print(f"\n TRAINING COMPLETE  {MODEL_OUT}")

