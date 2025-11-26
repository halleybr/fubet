import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

DATASET_PATH = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\training\global_training_dataset_v26.csv")
FEATURES_PATH = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\models\features_used_v26_strict.json")
MODELS_DIR = Path(r"C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models")


def make_labels(df: pd.DataFrame) -> pd.DataFrame:
    cols = set(df.columns)

    # Over 2.5 goals label (from goals_home + goals_away)
    if "label_over25" not in cols and {"goals_home", "goals_away"}.issubset(cols):
        gh = pd.to_numeric(df["goals_home"], errors="coerce").fillna(0)
        ga = pd.to_numeric(df["goals_away"], errors="coerce").fillna(0)
        df["label_over25"] = ((gh + ga) > 2).astype(int)

    # BTTS label (both teams scored)
    if "label_btts" not in cols and {"goals_home", "goals_away"}.issubset(cols):
        gh = pd.to_numeric(df["goals_home"], errors="coerce").fillna(0)
        ga = pd.to_numeric(df["goals_away"], errors="coerce").fillna(0)
        df["label_btts"] = ((gh > 0) & (ga > 0)).astype(int)

    # Corners > 9.5 label (from corners_over95_label if present)
    if "label_corners_over95" not in cols and "corners_over95_label" in cols:
        df["label_corners_over95"] = pd.to_numeric(df["corners_over95_label"], errors="coerce").fillna(0).astype(int)

    return df


def load_features() -> list:
    if FEATURES_PATH.exists():
        with FEATURES_PATH.open("r", encoding="utf-8") as f:
            feats = json.load(f)
        return feats
    else:
        # fallback: all numeric non-label columns
        return []


def main():
    print(f"Loading dataset: {DATASET_PATH}")
    df = pd.read_csv(DATASET_PATH)
    print(f"Total rows in dataset: {len(df)}")

    df = make_labels(df)
    cols = set(df.columns)

    feature_list = load_features()
    if feature_list:
        feature_cols = [c for c in feature_list if c in cols]
    else:
        blacklist = {
            "date",
            "fixture_id",
            "goals_home",
            "goals_away",
            "label_over25",
            "label_btts",
            "label_corners_over95",
            "label_cards_over35",
            "corners_over95_label",
        }
        feature_cols = [
            c
            for c in df.columns
            if c not in blacklist and df[c].dtype != "object"
        ]

    print(f"Number of features used: {len(feature_cols)}")

    for col in feature_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df[feature_cols] = df[feature_cols].replace([np.inf, -np.inf], np.nan)
    df[feature_cols] = df[feature_cols].fillna(0)

    models = [
        ("over25", "label_over25"),
        ("btts", "label_btts"),
        ("corners_over95", "label_corners_over95"),
        ("cards_over35", "label_cards_over35"),
    ]

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    for name, label_col in models:
        if label_col not in df.columns:
            print(f"[SKIP] {name}: label column '{label_col}' not found.")
            continue

        y = pd.to_numeric(df[label_col], errors="coerce").fillna(0).astype(int)
        X = df[feature_cols].values

        if y.nunique() < 2:
            print(f"[SKIP] {name}: label '{label_col}' has <2 classes.")
            continue

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=y,
        )

        print(f"\n=== Training model: {name} ===")
        model = XGBClassifier(
            n_estimators=400,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="binary:logistic",
            eval_metric="logloss",
            tree_method="hist",
            n_jobs=-1,
        )

        model.fit(X_train, y_train)

        y_proba = model.predict_proba(X_test)[:, 1]
        y_pred = (y_proba >= 0.5).astype(int)

        acc = accuracy_score(y_test, y_pred)
        try:
            auc = roc_auc_score(y_test, y_proba)
        except ValueError:
            auc = float("nan")

        pos_rate = y.mean()

        print(f"[{name}] accuracy={acc:.3f} | AUC={auc:.3f} | pos_rate={pos_rate:.3f}")

        out_path = MODELS_DIR / f"{name}_v27_anti_leak.pkl"
        joblib.dump({"model": model, "features": feature_cols}, out_path)
        print(f"[SAVED] {out_path}")


if __name__ == "__main__":
    main()
