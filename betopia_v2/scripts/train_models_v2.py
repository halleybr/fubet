"""
train_models_v2.py  (FIXED: removes string columns)

Trains 4 footy_oracle V2 ML models:
- Goals Over 2.5
- BTTS
- Corners Over 9.5
- Cards Over 3.5

Models saved to: footy_oracle_v2/models/
"""

import os
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.ensemble import RandomForestClassifier
import pickle

DATA_DIR = Path("footy_oracle_v2/data")
MODEL_DIR = Path("footy_oracle_v2/models")
MODEL_DIR.mkdir(exist_ok=True)

TARGETS = {
    "goals": ("training_goals_over25.csv", "over25_label"),
    "btts": ("training_btts.csv", "btts_label"),
    "corners": ("training_corners_over95.csv", "corners_over95_label"),
    "cards": ("training_cards_over35.csv", "cards_over35_label")
}

def load_dataset(filename, label_col):
    df = pd.read_csv(DATA_DIR / filename)

    # FILTER NUMERIC FEATURES ONLY
    # Note: we exclude fixture_id, team names, league_id, season, etc.
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

    # Remove label columns from feature list
    if label_col in numeric_cols:
        numeric_cols.remove(label_col)

    # Final feature set
    X = df[numeric_cols]
    y = df[label_col]

    return X, y

def train_one_model(name, filename, label_col):
    print(f"\n=== Training model: {name.upper()} ===")

    X, Y = load_dataset(filename, label_col)

    X_train, X_test, y_train, y_test = train_test_split(
        X, Y, test_size=0.2, shuffle=True, random_state=42
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        n_jobs=-1,
        random_state=42
    )

    model.fit(X_train, y_train)

    preds = model.predict_proba(X_test)[:, 1]
    preds_bin = model.predict(X_test)

    acc = accuracy_score(y_test, preds_bin)

    try:
        auc = roc_auc_score(y_test, preds)
    except:
        auc = 0.5

    print(f"Accuracy: {acc:.4f}")
    print(f"AUC:      {auc:.4f}")

    # Save the model
    outpath = MODEL_DIR / f"{name}_model.pkl"
    with open(outpath, "wb") as f:
        pickle.dump(model, f)

    print(f"Saved model → {outpath}")

def main():
    print("=== footy_oracle V2 — Training All Models ===")

    for name, (filename, label) in TARGETS.items():
        train_one_model(name, filename, label)

    print("\n=== TRAINING COMPLETE ===")
    print(f"Models saved → {MODEL_DIR}")

if __name__ == "__main__":
    main()
