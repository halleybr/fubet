# Betopia V26 — Cloud Training Instructions for Bhindi AI

## Files required (already in repo)
- betopia_v2/derived/training_v26_clean/global_training_dataset_v26.csv
- betopia_v2/models/features_used_v26_strict.json
- betopia_v2/train_in_github.py

## Training (run in GitHub Codespaces or any cloud env)
pip install pandas numpy scikit-learn xgboost lightgbm joblib
python betopia_v2/train_in_github.py

## Output models saved automatically:
betopia_v2/models_trained_by_bhindi/

Files created:
- goals_model.pkl
- btts_model.pkl
- corners_model.pkl
- cards_model.pkl
- training_report.json

## Commit back:
git add betopia_v2/models_trained_by_bhindi/*
git commit -m "Bhindi: retrained Betopia V26 models"
git push
