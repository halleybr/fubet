import json
from datetime import datetime
from pathlib import Path

# =============== PATHS ===============
HUB_METRICS = Path(r"C:\Users\Danny\oracle-hub\metrics")
MODELS_DIR = Path(r"C:\Users\Danny\football-betting-ai-system\betopia_v2\models")

# =============== MODEL FILES ===============
models = {
    "over25": "over25_v27_anti_leak.pkl",
    "btts": "btts_v27_anti_leak.pkl",
    "corners_over95": "corners_over95_v27_anti_leak.pkl",
    "cards_over35": "cards_over35_v27_anti_leak.pkl"
}

# Confirm existence
model_status = {}
for key, file in models.items():
    model_status[key] = (MODELS_DIR / file).exists()

# =============== METRICS (STATIC FOR NOW – v27 RESULTS) ===============
metrics = {
    "over25": {"accuracy": 0.719, "auc": 0.814},
    "btts": {"accuracy": 0.702, "auc": 0.800},
    "corners_over95": {"accuracy": 0.919, "auc": 0.972},
    "cards_over35": {"accuracy": 0.872, "auc": 0.946}
}

# =============== JSON OUTPUTS ===============

# 1. status.json
status_payload = {
    "last_updated": datetime.utcnow().isoformat() + "Z",
    "models_available": model_status
}
(HUB_METRICS / "status.json").write_text(json.dumps(status_payload, indent=4))

# 2. last_training.json
training_payload = {
    "trained_at": datetime.utcnow().isoformat() + "Z",
    "version": "v27_anti_leak",
    "models": list(models.values())
}
(HUB_METRICS / "last_training.json").write_text(json.dumps(training_payload, indent=4))

# 3. models_deployed.json
deploy_payload = {
    "active_models": models,
    "paths": {k: str(MODELS_DIR / v) for k, v in models.items()}
}
(HUB_METRICS / "models_deployed.json").write_text(json.dumps(deploy_payload, indent=4))

# 4. accuracy_30d.json
acc_payload = {
    "updated": datetime.utcnow().isoformat() + "Z",
    "metrics": metrics
}
(HUB_METRICS / "accuracy_30d.json").write_text(json.dumps(acc_payload, indent=4))

print("✅ Export complete. JSON files updated in oracle-hub/metrics/")
