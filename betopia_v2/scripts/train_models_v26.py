import pandas as pd
import json
import joblib
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

DATA_PATH = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\derived\training_v26_clean\global_training_dataset_v26.csv'
FEATURES_PATH = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models\features_used_v26_strict.json'
MODELS_DIR = r'C:\Users\Danny\football-betting-ai-system\footy_oracle_v2\models'

with open(FEATURES_PATH, 'r') as f:
    FEATURES = json.load(f)

df = pd.read_csv(DATA_PATH)
df = df.dropna(subset=FEATURES)

X = df[FEATURES]
y_goals = df['over25_label']
y_btts = df['btts_label']
y_corners = df['corners_over95_label']
y_cards = df['cards_over35_label']

models = {
    'goals_model.pkl': XGBClassifier(
        n_estimators=600, max_depth=7, learning_rate=0.03, subsample=0.9, colsample_bytree=0.9, eval_metric='auc'),
    'btts_model.pkl': XGBClassifier(
        n_estimators=500, max_depth=6, learning_rate=0.03, subsample=0.9, colsample_bytree=0.9, eval_metric='auc'),
    'corners_model.pkl': LGBMClassifier(
        n_estimators=700, learning_rate=0.03, num_leaves=45, subsample=0.9, colsample_bytree=0.9),
    'cards_model.pkl': LGBMClassifier(
        n_estimators=600, learning_rate=0.03, num_leaves=40, subsample=0.9, colsample_bytree=0.9)
}

labels = {
    'goals_model.pkl': y_goals,
    'btts_model.pkl': y_btts,
    'corners_model.pkl': y_corners,
    'cards_model.pkl': y_cards
}

report = {}

for model_name, model in models.items():
    print(f'Training {model_name}...')
    model.fit(X, labels[model_name])
    preds = model.predict_proba(X)[:, 1]
    auc = roc_auc_score(labels[model_name], preds)
    joblib.dump(model, f'{MODELS_DIR}\\{model_name}')
    report[model_name] = {'auc': float(auc)}

with open(f'{MODELS_DIR}\\training_report.json', 'w') as f:
    json.dump(report, f, indent=2)

print('DONE.')
