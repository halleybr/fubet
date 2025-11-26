import pandas as pd
import numpy as np
from typing import Optional, Dict, Any

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    roc_auc_score,
    classification_report,
    confusion_matrix,
)
from xgboost import XGBClassifier

# --------------------------------------------------
# Train Goals Over 2.5 Model
# --------------------------------------------------

def train_goals_model(data_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Trains the Over 2.5 Goals model using the provided dataset.

    Parameters
    ----------
    data_path : Optional[str]
        Path to the training CSV file. If None, defaults to:
        data/training/global_training_dataset_v26.csv

    Returns
    -------
    Dict containing:
        - model
        - auc
        - accuracy
        - feature_importances
        - metrics
    """

    if data_path is None:
        data_path = "data/training/global_training_dataset_v26.csv"

    print(f"Loading dataset: {data_path}")
    df = pd.read_csv(data_path)

    # Label for goals over 2.5
    y = df["label_over25"]
    X = df.drop(
        [
            "label_over25",
            "label_btts",
            "label_corners95",
            "label_cards35",
        ],
        axis=1,
        errors="ignore",
    )

    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42
    )

    # Model
    model = XGBClassifier(
        n_estimators=400,
        learning_rate=0.03,
        max_depth=6,
        subsample=0.85,
        colsample_bytree=0.85,
        eval_metric="logloss",
        tree_method="hist",
    )

    print("Training Over 2.5 Goals model...")
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    probs = model.predict_proba(X_test)[:, 1]

    # Metrics
    accuracy = accuracy_score(y_test, preds)
    auc = roc_auc_score(y_test, probs)

    print(f"Accuracy: {accuracy:.4f}")
    print(f"AUC: {auc:.4f}")

    metrics = classification_report(y_test, preds)
    print(metrics)

    return {
        "model": model,
        "accuracy": accuracy,
        "auc": auc,
        "feature_importances": model.feature_importances_,
        "metrics": metrics,
    }
