"""
footy_oracle V2 Anti-Leak Trainer (FINAL FIXED VERSION)
Removes ALL current-match corners/cards leakage columns.
"""

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss
from xgboost import XGBClassifier


# ----------------------
# PATHS
# ----------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------
# CORRECT LABELS (from your original trainer)
# ----------------------
TRAINING_FILES = {
    "goals_over25": ("training_goals_over25.csv", "over25_label"),
    "btts": ("training_btts.csv", "btts_label"),
    "corners_over95": ("training_corners_over95.csv", "corners_over95_label"),
    "cards_over35": ("training_cards_over35.csv", "cards_over35_label"),
}


# ----------------------
# HARD-REMOVED CURRENT-MATCH LEAK COLUMNS
# ----------------------
LEAK_COLUMNS_EXACT = {
    "home_corners",
    "away_corners",
    "home_yellow",
    "away_yellow",
    "home_red",
    "away_red",
    "home_corners.1",
    "away_corners.1",
    "home_yellow.1",
    "away_yellow.1",
    "home_red.1",
    "away_red.1",
}


# ----------------------
# METADATA WE NEVER USE
# ----------------------
META_EXCLUDE = {
    "fixture_id", "match_id",
    "date", "kickoff", "kickoff_ts", "timestamp",
    "season", "season_id", "league_id",
    "league", "country",
    "home_team", "away_team",
    "home_team_id", "away_team_id",
    "status", "round", "stage",
}

# ----------------------
# ANY NAME PATTERN THAT MIGHT LEAK
# ----------------------
LEAK_PATTERNS = [
    "label",
    "total",
    "score",
    "result",
    "winner",
    "ft_",
    "ht_",
]


# ----------------------
# REMOVE LEAKS
# ----------------------
def remove_leaks(df: pd.DataFrame, label_col: str):

    drop_cols = set()

    # Remove exact leak columns
    for c in df.columns:
        if c in LEAK_COLUMNS_EXACT:
            drop_cols.add(c)

    # Remove metadata
    for c in df.columns:
        if c in META_EXCLUDE:
            drop_cols.add(c)

    # Remove leak patterns
    for c in df.columns:
        lc = c.lower()
        if any(pat in lc for pat in LEAK_PATTERNS):
            drop_cols.add(c)

    # Remove the target label itself
    drop_cols.add(label_col)

    return df.drop(columns=list(drop_cols), errors="ignore")


# ----------------------
# ALLOW ONLY LEGIT ROLLING FEATURES
# ----------------------
def whitelist_features(df: pd.DataFrame):
    allowed = []

    for c in df.columns:
        if (c.startswith("home_") or c.startswith("away_")):
            # Only keep rolling/stats columns, NOT raw match stats
            if (
                "_avg_" in c
                or "_rate_" in c
                or "_rolling_" in c
                or "_form_" in c
            ):
                allowed.append(c)

    X = df[allowed].select_dtypes(include=[np.number])
    return X, allowed


# ----------------------
# TRAIN ONE MODEL
# ----------------------
def train_one(name, csv_file, label_col):

    print(f"\n=== Training model: {name.upper()} ===")

    df = pd.read_csv(DATA_DIR / csv_file)
    y = df[label_col].astype(int)

    df = remove_leaks(df, label_col)
    X, used = whitelist_features(df)

    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

    if X.shape[1] == 0:
        raise ValueError(f"No usable numerical rolling features for {name}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    model = XGBClassifier(
        n_estimators=450,
        max_depth=5,
        learning_rate=0.045,
        subsample=0.90,
        colsample_bytree=0.90,
        reg_lambda=1.3,
        eval_metric="logloss",
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    preds = (proba >= 0.5).astype(int)

    acc = accuracy_score(y_test, preds)
    auc = roc_auc_score(y_test, proba)
    ll = log_loss(y_test, proba)

    print(f"Rows: {len(df)}")
    print(f"Features used: {X.shape[1]}")
    print(f"Accuracy: {acc:.4f}")
    print(f"AUC:      {auc:.4f}")
    print(f"LogLoss:  {ll:.4f}")

    return model, used, {
        "accuracy": float(acc),
        "auc": float(auc),
        "logloss": float(ll),
        "rows": int(len(df)),
        "features": int(X.shape[1])
    }


# ----------------------
# MAIN
# ----------------------
def main():

    models = {}
    feature_map = {}
    report = {}

    for name, (csv, label) in TRAINING_FILES.items():
        model, used_cols, stats = train_one(name, csv, label)
        models[name] = model
        feature_map[name] = used_cols
        report[name] = stats

        with open(MODELS_DIR / f"model_{name}.pkl", "wb") as f:
            pickle.dump(model, f)

    with open(MODELS_DIR / "footy_oracle_v2_models.pkl", "wb") as f:
        pickle.dump(models, f)

    with open(MODELS_DIR / "feature_columns.json", "w") as f:
        json.dump(feature_map, f, indent=2)

    with open(MODELS_DIR / "training_report.json", "w") as f:
        json.dump(report, f, indent=2)

    print("\n=== footy_oracle V2 — Anti-Leak Training Complete ===")
    print("Models saved to:", MODELS_DIR)


if __name__ == "__main__":
    main()
