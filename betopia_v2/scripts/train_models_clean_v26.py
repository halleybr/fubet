import pandas as pd
import numpy as np
import json
from pathlib import Path
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "derived" / "training" / "global_training_dataset_v26.csv"
MODEL_DIR = ROOT / "models"
MODEL_DIR.mkdir(exist_ok=True, parents=True)

TARGETS = {
    "over25": "over25_label",
    "btts": "btts_label",
    "corners_over95": "corners_over95_label",
    "cards_over35": "cards_over35_label"
}

def load_data():
    df = pd.read_csv(DATA_PATH, low_memory=False)
    print(f"Loaded V26: {df.shape}")
    return df

def drop_leaks(df):
    leak_cols = []
    for c in df.columns:
        lc = c.lower()
        if any(z in lc for z in [
            "goal", "score", "corner", "card", "red", "yellow",
            "ft_", "_fulltime", "result"
        ]):
            if "rolling" not in lc:
                leak_cols.append(c)
        if "fixture_id" in lc or "team" == lc or "league" in lc:
            leak_cols.append(c)
        if df[c].dtype == object:
            leak_cols.append(c)

    leak_cols = list(set(leak_cols))
    X = df.drop(columns=leak_cols)
    print(f"Features after leak-drop: {X.shape[1]} columns")
    return X

def train_one(X, y, name):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=True, random_state=42
    )

    model = XGBClassifier(
        n_estimators=350,
        max_depth=6,
        learning_rate=0.06,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss",
        tree_method="hist"
    )

    model.fit(X_train, y_train)

    preds = model.predict_proba(X_test)[:,1]
    acc = accuracy_score(y_test, (preds >= 0.5).astype(int))
    try:
        auc = roc_auc_score(y_test, preds)
    except:
        auc = None

    print(f"\n=== MODEL: {name} ===")
    print(f"Accuracy: {acc:.4f}")
    print(f"AUC: {auc}")

    pkl_path = MODEL_DIR / f"model_{name}.pkl"
    json_path = MODEL_DIR / f"model_{name}.json"

    model.save_model(str(json_path))
    import pickle
    with open(pkl_path, "wb") as f:
        pickle.dump(model, f)

    print(f"Saved: {pkl_path}")
    print(f"Saved: {json_path}")

    return model

def main():
    df = load_data()

    full_X = drop_leaks(df)
    models = {}
    features_path = MODEL_DIR / "features_used_v26.json"
    features_path.write_text(json.dumps(list(full_X.columns), indent=2))

    for name, target in TARGETS.items():
        y = df[target].astype(int)
        model = train_one(full_X, y, name)
        models[name] = model

    print("\nAll models trained successfully.")

if __name__ == "__main__":
    main()
