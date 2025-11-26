"""
footy_oracle V2 - EPL Model Training (20212023)

Trains 4 models:
- Over 2.5 Goals
- BTTS
- Over 9.5 Corners
- Over 3.5 Cards

Loads dataset built from assemble_training_data_full_v2.py.
Saves trained models to footy_oracle_v2/models/.
"""

import pandas as pd
import os
from pathlib import Path
import pickle
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score
from xgboost import XGBClassifier

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "epl_training_dataset_full.csv"
MODEL_DIR = PROJECT_ROOT / "models"

MODEL_DIR.mkdir(exist_ok=True)

def prepare_target(row):
    return {
        "goals_over25": 1 if (row["home_goals"] + row["away_goals"]) > 2 else 0,
        "btts": 1 if (row["home_goals"] > 0 and row["away_goals"] > 0) else 0,
        "corners_over95": 1,  # placeholder, corners not in fixtures-level yet
        "cards_over35": 1,    # placeholder
    }

def train_single_model(df, target_col, model_name):
    print(f"\n=== Training model: {model_name} ===")

    X = df.drop(columns=[
        "home_goals", "away_goals",
        "goals_over25", "btts",
        "fixture_id", "date", "home_team", "away_team", "season", "round"
    ], errors="ignore")

    y = df[target_col]

    X = X.fillna(0)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=250,
        learning_rate=0.05,
        max_depth=5,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        random_state=42
    )

    model.fit(X_train, y_train)

    preds_proba = model.predict_proba(X_test)[:, 1]
    preds = model.predict(X_test)

    acc = accuracy_score(y_test, preds)
    auc = roc_auc_score(y_test, preds_proba)
    loss = log_loss(y_test, preds_proba)

    print(f"Accuracy: {acc:.4f}")
    print(f"AUC-ROC: {auc:.4f}")
    print(f"LogLoss: {loss:.4f}")

    out_path = MODEL_DIR / f"{model_name}.pkl"
    with open(out_path, "wb") as f:
        pickle.dump(model, f)

    print(f"Saved model  {out_path}")

def main():
    print("=== footy_oracle V2  Training EPL Models ===")
    df = pd.read_csv(DATA_PATH)

    df["goals_over25"] = df.apply(lambda r: 1 if (r["home_goals"] + r["away_goals"]) > 2 else 0, axis=1)
    df["btts"] = df.apply(lambda r: 1 if (r["home_goals"] > 0 and r["away_goals"] > 0) else 0, axis=1)

    train_single_model(df, "goals_over25", "epl_goals_over25_v2")
    train_single_model(df, "btts", "epl_btts_v2")

    print("\n=== DONE: EPL Models Trained ===")

if __name__ == "__main__":
    main()

