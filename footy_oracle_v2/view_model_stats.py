import pandas as pd
import joblib
from pathlib import Path
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')

DATAFILE = BASE / 'derived' / 'training' / 'global_training_dataset.csv'
df = pd.read_csv(DATAFILE).fillna(0)

FEATURES = [
    c for c in df.columns if c not in [
        'match_id','league','season',
        'goals_home','goals_away',
        'btts','over25','corners_over95','cards_over35'
    ]
]

models = {
    'over25': ('over25.pkl', 'over25'),
    'btts': ('btts.pkl', 'btts'),
    'corners': ('corners_over95.pkl', 'corners_over95'),
    'cards': ('cards_over35.pkl', 'cards_over35')
}

def show_stats(name, file, label):
    print('\\n======================================')
    print(f'MODEL: {name}')
    print('======================================')

    model = joblib.load(BASE / 'models' / file)

    X = df[FEATURES]
    y = df[label]

    preds = model.predict(X)
    proba = model.predict_proba(X)[:,1] if model.predict_proba(X).shape[1] > 1 else model.predict_proba(X)[:,0]

    print('Accuracy:', accuracy_score(y, preds))
    print('Precision:', precision_score(y, preds, zero_division=0))
    print('Recall:', recall_score(y, preds, zero_division=0))
    print('F1:', f1_score(y, preds, zero_division=0))
    try:
        print('ROC AUC:', roc_auc_score(y, proba))
    except:
        print('ROC AUC: N/A')

    print('\nConfusion Matrix:')
    print(confusion_matrix(y, preds))

    print('\nTop 20 Features:')
    importances = model.feature_importances_
    fi = sorted(zip(FEATURES, importances), key=lambda x: x[1], reverse=True)
    for f, v in fi[:20]:
        print(f'{f}: {v:.5f}')

for name, (file, label) in models.items():
    show_stats(name, file, label)
