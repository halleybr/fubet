import os
import json
import pickle
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss
from xgboost import XGBClassifier

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR / "models"

OUT_DIR.mkdir(exist_ok=True)

LEAGUES = {
    "laliga": "laliga_training_dataset_full.csv",
    "seriea": "seriea_training_dataset_full.csv",
    "bundesliga": "bundesliga_training_dataset_full.csv",
    "ligue1": "ligue1_training_dataset_full.csv",
}

TARGETS = {
    "over25": "over25",
    "btts": "btts"
}


def train_model(df, target_name):
    feature_cols = [
        col for col in df.columns
        if col not in ["fixture_id", "home_team", "away_team", "date",
                       "league_id", "season", "round",
                       "btts", "over25"]
    ]

    X = df[feature_cols]
    y = df[target_name]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss"
    )

    model.fit(X_train, y_train)

    preds = model.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, (preds > 0.5).astype(int))
    auc = roc_auc_score(y_test, preds)
    ll = log_loss(y_test, preds)

    return model, acc, auc, ll


def main():
    print("=== TRAINING BIG 5 LEAGUE MODELS ===")

    for league_name, filename in LEAGUES.items():
        path = DATA_DIR / filename
        print(f"\n--- {league_name.upper()} ---")
        print(f"Loading {path}")

        df = pd.read_csv(path)

        for label_name, target in TARGETS.items():
            print(f"\nTraining model: {league_name}_{label_name}_v2")

            model, acc, auc, ll = train_model(df, target)

            out_file = OUT_DIR / f"{league_name}_{label_name}_v2.pkl"
            pickle.dump(model, open(out_file, "wb"))

            print(f"Accuracy: {acc:.4f}")
            print(f"AUC:      {auc:.4f}")
            print(f"LogLoss:  {ll:.4f}")
            print(f"Saved  {out_file}")

    print("\n=== DONE: Big 5 models trained ===")


if __name__ == "__main__":
    main()

