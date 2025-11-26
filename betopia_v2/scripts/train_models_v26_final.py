import pandas as pd
import json
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "derived" / "training" / "global_training_dataset_v26.csv"
FEATURES_FILE = ROOT / "models" / "features_used_v26_strict.json"
MODELS_DIR = ROOT / "models"

LABELS = {
    "over25": "over25_label",
    "btts": "btts_label",
    "corners_over95": "corners_over95_label",
    "cards_over35": "cards_over35_label"
}

def load_features():
    with open(FEATURES_FILE, "r") as f:
        return json.load(f)

def train_one(name, df, features):
    label = LABELS[name]
    X = df[features].fillna(0)
    y = df[label].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, shuffle=True
    )

    model = XGBClassifier(
        n_estimators=500,
        max_depth=6,
        learning_rate=0.03,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        tree_method="hist"
    )

    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    probs = model.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, preds)
    try:
        auc = roc_auc_score(y_test, probs)
    except:
        auc = 0.5

    out_path = MODELS_DIR / f"model_{name}.pkl"
    joblib.dump(model, out_path)

    print(f"=== {name.upper()} ===")
    print("Accuracy:", acc)
    print("AUC:", auc)
    print("Saved:", out_path)
    print()

def main():
    print("Loading:", DATASET)
    df = pd.read_csv(DATASET, low_memory=False)

    print("Loading strict features:", FEATURES_FILE)
    features = load_features()

    for name in LABELS.keys():
        train_one(name, df, features)

    print("Training complete.")

if __name__ == "__main__":
    main()
