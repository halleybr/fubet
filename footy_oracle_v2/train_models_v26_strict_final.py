import os
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import joblib

BASE = Path("C:/Users/Danny/football-betting-ai-system/footy_oracle_v2")
DATAFILE = BASE / "derived" / "training" / "global_training_dataset.csv"

df = pd.read_csv(DATAFILE)

# FIX: remove all NaN
df = df.fillna(0)

FEATURES = [
    col for col in df.columns
    if col not in ["match_id", "league", "season",
                   "goals_home", "goals_away",
                   "btts", "over25",
                   "corners_over95", "cards_over35"]
]

def train_one(label, outfile):
    X = df[FEATURES]
    y = df[label]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=True, random_state=42
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)
    joblib.dump(model, outfile)
    print(f"Saved: {outfile}")

train_one("over25", BASE / "models" / "over25.pkl")
train_one("btts", BASE / "models" / "btts.pkl")
train_one("corners_over95", BASE / "models" / "corners_over95.pkl")
train_one("cards_over35", BASE / "models" / "cards_over35.pkl")

print("ALL MODELS TRAINED.")
