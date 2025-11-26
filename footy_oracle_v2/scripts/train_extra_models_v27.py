import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, mean_absolute_error
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
import joblib
from pathlib import Path

DATASET = r"C:\Users\Danny\football-betting-ai-system\betopia_v2\derived\training\global_training_dataset_v26.csv"
MODELS_DIR = Path(r"C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

EXTRA_MODELS = {
    "red_card": {
        "label": "red_card_label",
        "type": "binary"
    },
    "bookings_points": {
        "label": "bookings_points_label",
        "type": "regression"
    },
    "win_by_2": {
        "label": "win_by_2_label",
        "type": "binary"
    },
}


def main():
    print(f"Loading dataset: {DATASET}")
    df = pd.read_csv(DATASET)

    # Drop rows missing labels
    for name, cfg in EXTRA_MODELS.items():
        label_col = cfg["label"]

        if label_col not in df.columns:
            print(f"[SKIP] {name}: missing label column '{label_col}'")
            continue

        sub = df.dropna(subset=[label_col]).copy()

        y = sub[label_col]
        X = sub.drop(columns=[label_col])

        # Remove leakage columns (anything with "goals_" or date or team names)
        leakage_cols = [c for c in X.columns if any(bad in c.lower() for bad in [
            "goals_home", "goals_away", "fixture", "date", "team", "win", "result"
        ])]

        X = X.drop(columns=leakage_cols)

        X = X.apply(pd.to_numeric, errors="coerce").fillna(0)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y if cfg["type"] == "binary" else None
        )

        if cfg["type"] == "binary":
            model = RandomForestClassifier(n_estimators=300, random_state=42)
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            probs = model.predict_proba(X_test)[:, 1]

            acc = accuracy_score(y_test, preds)
            auc = roc_auc_score(y_test, probs)

            print(f"\n=== {name.upper()} ===")
            print(f"accuracy={acc:.3f} | AUC={auc:.3f} | pos_rate={y.mean():.3f}")

        else:
            model = RandomForestRegressor(n_estimators=300, random_state=42)
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            mae = mean_absolute_error(y_test, preds)

            print(f"\n=== {name.upper()} (REGRESSION) ===")
            print(f"MAE={mae:.3f}")

        out_path = MODELS_DIR / f"{name}_v27.pkl"
        joblib.dump(model, out_path)
        print(f"[SAVED] {out_path}")


if __name__ == "__main__":
    main()
