# ============================================================
# SYSTEM PATH FIX (REQUIRED SO IMPORTS WORK)
# ============================================================
import sys
from pathlib import Path

# Add project root so we can import smart_bets_ai.*
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

# ============================================================
# IMPORTS
# ============================================================
import pickle
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import numpy as np

from smart_bets_ai.dummy_model import DummyModel

# Import routers
from routes.golden_bets import router as golden_bets_router
from routes.value_bets import router as value_bets_router
from routes.bet_builder import router as bet_builder_router

# ============================================================
# MODEL PATHS
# ============================================================
BASE = Path(__file__).resolve().parents[1]
MODEL_FILE = BASE / "smart_bets_ai" / "models" / "trained_models.pkl"

smart_bets_models = None

# ============================================================
# LOAD MODELS
# ============================================================
def load_smart_bets_models():
    global smart_bets_models
    try:
        with open(MODEL_FILE, "rb") as f:
            smart_bets_models = pickle.load(f)
        print("✅ Loaded Smart Bets Models:", smart_bets_models.keys())
    except Exception as e:
        print("❌ Failed to load Smart Bets Models:", e)
        smart_bets_models = None


# ============================================================
# REQUEST MODEL (API INPUT)
# ============================================================
class PredictionRequest(BaseModel):
    home_goals: float
    away_goals: float


# ============================================================
# FASTAPI APP
# ============================================================
app = FastAPI(
    title="Football Betting AI System",
    description="ML-powered football betting predictions API",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(golden_bets_router)
app.include_router(value_bets_router)
app.include_router(bet_builder_router)


@app.on_event("startup")
def startup():
    print("🚀 Starting Football Betting AI API...")
    load_smart_bets_models()


# ============================================================
# PREDICTION ENDPOINT
#  - Uses 10 features expected by the model
#  - Fills the 8 missing ones with 0 for now
# ============================================================
@app.post("/api/smart-bets/predict")
def predict(req: PredictionRequest):
    if smart_bets_models is None:
        return {"error": "Smart Bets models not loaded."}

    # The model was trained with these 10 features:
    # [
    #   home_goals,
    #   away_goals,
    #   shots_home,
    #   shots_away,
    #   shots_total_home,
    #   shots_total_away,
    #   corners_home,
    #   corners_away,
    #   yellow_cards_home,
    #   yellow_cards_away,
    # ]
    #
    # Right now the API only gets home_goals + away_goals,
    # so we fill the rest with 0 to match the shape.
    row = np.array([[
        req.home_goals,  # home_goals
        req.away_goals,  # away_goals
        0,               # shots_home
        0,               # shots_away
        0,               # shots_total_home
        0,               # shots_total_away
        0,               # corners_home
        0,               # corners_away
        0,               # yellow_cards_home
        0,               # yellow_cards_away
    ]])

    goals_model = smart_bets_models["goals"]
    btts_model = smart_bets_models["btts"]
    corners_model = smart_bets_models["corners"]
    cards_model = smart_bets_models["cards"]

    return {
        "prob_over25_goals": float(goals_model.predict_proba(row)[0][1]),
        "prob_btts": float(btts_model.predict_proba(row)[0][1]),
        "prob_over95_corners": float(corners_model.predict_proba(row)[0][1]),
        "prob_over35_cards": float(cards_model.predict_proba(row)[0][1]),
    }


# ============================================================
# HEALTH CHECK
# ============================================================
@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "smart_bets_loaded": smart_bets_models is not None,
    }


@app.get("/")
def root():
    return {
        "message": "Football Betting AI System API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/api/health",
            "smart_bets": "/api/smart-bets/predict",
            "golden_bets": "/api/v1/predictions/golden-bets",
            "golden_bets_config": "/api/v1/predictions/golden-bets/config",
            "value_bets": "/api/v1/predictions/value-bets",
            "value_bets_config": "/api/v1/predictions/value-bets/config",
            "bet_builder": "/api/v1/predictions/bet-builder-of-the-day",
            "bet_builder_config": "/api/v1/predictions/bet-builder-of-the-day/config"
        }
    }
