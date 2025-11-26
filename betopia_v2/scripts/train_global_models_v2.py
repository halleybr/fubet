import pandas as pd
from pathlib import Path
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
import pickle

BASE = Path("footy_oracle_v2")
DATAFILE = BASE / "derived" / "training" / "global_training_dataset.csv"
OUTFILE = BASE / "models" / "footy_oracle_v2_global_models.pkl"

df = pd.read_csv(DATAFILE)

# Clean dataset
df = df[
    (df["goals_home"].notna()) &
    (df["goals_away"].notna()) &
    (df["corners_total"] >= 0) &
    (df["cards_total"] >= 0)
]

features = ["goals_home", "goals_away", "corners_total", "cards_total"]

targets = {
    "btts": "btts",
    "over25": "over25",
    "corners_over95": "corners_over95",
    "cards_over35": "cards_over35"
}

models = {}

for label, col in targets.items():
    X = df[features]
    y = df[col]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=250,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="logloss"
    )

    model.fit(X_train, y_train)

    preds = model.predict(X_test)

    acc = accuracy_score(y_test, preds)

    try:
        auc = roc_auc_score(y_test, preds)
    except:
        auc = None

    print(f"=== {label.upper()} ===")
    print("Accuracy:", round(acc, 4))
    print("AUC:", auc)
    print()

    models[label] = model

OUTFILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTFILE, "wb") as f:
    pickle.dump(models, f)

print("DONE: Global models saved to", OUTFILE)
