"""
Model Training for Smart Bets AI
Trains models for the 2 supported markets:
- goals (over 2.5)
- btts (both teams to score)
"""

import os
import sys
import json
import pickle
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score
from xgboost import XGBClassifier
import warnings

warnings.filterwarnings("ignore")

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from smart_bets_ai.features import FeatureEngineer


class ModelTrainer:
    def __init__(self, models_dir="smart_bets_ai/models"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)

        self.feature_engineer = FeatureEngineer()
        self.models = {}
        self.metrics = {}

        self.model_params = {
            "n_estimators": 200,
            "max_depth": 6,
            "learning_rate": 0.05,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "random_state": 42,
            "eval_metric": "logloss",
        }

    def load_training_data(self, data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        rows = []
        for m in data["matches"]:
            rows.append({
                "home_goals": m.get("home_goals", 0),
                "away_goals": m.get("away_goals", 0),
                "label_over25": m.get("label_over25", 0),
                "label_btts": m.get("label_btts", 0),
            })

        return pd.DataFrame(rows)

    def train_model(self, X_train, y_train, X_val, y_val, market):
        print(f"\nTraining {market.upper()}...")

        model = XGBClassifier(**self.model_params)
        model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            early_stopping_rounds=20,
            verbose=False
        )

        y_pred = model.predict(X_val)
        y_prob = model.predict_proba(X_val)[:, 1]

        acc = accuracy_score(y_val, y_pred)
        ll  = log_loss(y_val, y_prob)
        auc = roc_auc_score(y_val, y_prob)

        print(f"  Accuracy: {acc:.4f}")
        print(f"  LogLoss:  {ll:.4f}")
        print(f"  AUC-ROC:  {auc:.4f}")

        self.metrics[market] = {
            "accuracy": acc,
            "logloss": ll,
            "auc": auc
        }

        return model

    def train_all_markets(self, data_path, test_size=0.2):
        print("=====================================================")
        print("SMART BETS AI - TRAINING")
        print("=====================================================")

        df = self.load_training_data(data_path)

        markets = ["goals", "btts"]

        for market in markets:
            try:
                X, y = self.feature_engineer.prepare_training_data(df, market)

                if len(y.unique()) < 2:
                    print(f"Skipping {market}  only one class.")
                    continue

                X_train, X_val, y_train, y_val = train_test_split(
                    X, y, test_size=test_size, random_state=42, stratify=y
                )

                model = self.train_model(X_train, y_train, X_val, y_val, market)
                self.models[market] = model

            except Exception as e:
                print(f"Error training {market}: {e}")
                continue

        self.save_models()

        print("\nTRAINING COMPLETE")
        print("=====================================================")

    def save_models(self):
        out_path = self.models_dir / "trained_models.pkl"

        bundle = {
            "goals_model": self.models.get("goals"),
            "btts_model": self.models.get("btts"),
            "feature_columns": ["home_goals", "away_goals"],
            "metrics": self.metrics
        }

        with open(out_path, "wb") as f:
            pickle.dump(bundle, f)

        print(f"Saved all models  {out_path}")


def main():
    trainer = ModelTrainer()

    data_path = "smart_bets_ai/training_data/training_data_ready.json"

    if not os.path.exists(data_path):
        print(f"Training data missing at {data_path}")
        return

    trainer.train_all_markets(data_path)


if __name__ == "__main__":
    main()




