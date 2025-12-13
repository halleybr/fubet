from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Footy Oracle ML API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load models
BASE = Path(__file__).resolve().parents[0]
MODELS = BASE / "models"

try:
    MODEL_OVER25 = joblib.load(MODELS / "over25_v27_anti_leak.pkl")
    MODEL_BTTS = joblib.load(MODELS / "btts_v27_anti_leak.pkl")
    MODEL_CORNERS = joblib.load(MODELS / "corners_over95_v27_anti_leak.pkl")
    MODEL_CARDS = joblib.load(MODELS / "cards_over35_v27_anti_leak.pkl")
    logger.info("✅ All models loaded successfully")
except Exception as e:
    logger.error(f"❌ Error loading models: {e}")
    raise

# Request models
class FixtureFeatures(BaseModel):
    fixture_id: int
    home_team: str
    away_team: str
    league_id: int
    league_name: str
    date: str
    features: Dict[str, float]  # Feature dictionary
    odds: Optional[Dict[str, float]] = None

class PredictionRequest(BaseModel):
    fixtures: List[FixtureFeatures]

# Helper functions
def extract_features(fixture_data: Dict[str, float]) -> pd.DataFrame:
    """Convert fixture features dict to DataFrame for model input"""
    return pd.DataFrame([fixture_data])

def make_predictions(features_df: pd.DataFrame) -> Dict[str, Any]:
    """Generate predictions from all 4 models"""
    try:
        # Get probabilities from each model
        over25_prob = MODEL_OVER25.predict_proba(features_df)[0][1]
        btts_prob = MODEL_BTTS.predict_proba(features_df)[0][1]
        corners_prob = MODEL_CORNERS.predict_proba(features_df)[0][1]
        cards_prob = MODEL_CARDS.predict_proba(features_df)[0][1]
        
        return {
            "over_25_goals": {
                "probability": float(over25_prob),
                "prediction": bool(over25_prob > 0.5),
                "confidence": float(max(over25_prob, 1 - over25_prob))
            },
            "btts": {
                "probability": float(btts_prob),
                "prediction": bool(btts_prob > 0.5),
                "confidence": float(max(btts_prob, 1 - btts_prob))
            },
            "corners_over_95": {
                "probability": float(corners_prob),
                "prediction": bool(corners_prob > 0.5),
                "confidence": float(max(corners_prob, 1 - corners_prob))
            },
            "cards_over_35": {
                "probability": float(cards_prob),
                "prediction": bool(cards_prob > 0.5),
                "confidence": float(max(cards_prob, 1 - cards_prob))
            }
        }
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

def calculate_golden_bet_score(predictions: Dict, odds: Optional[Dict] = None) -> float:
    """Calculate golden bet score based on confidence and odds"""
    # Average confidence across all predictions
    confidences = [pred["confidence"] for pred in predictions.values()]
    avg_confidence = sum(confidences) / len(confidences)
    
    # Bonus for high-confidence predictions
    high_conf_count = sum(1 for c in confidences if c > 0.75)
    confidence_bonus = high_conf_count * 0.1
    
    # Odds bonus if available
    odds_bonus = 0
    if odds:
        # Prefer odds between 1.5 and 3.0 (sweet spot)
        for market, odd_value in odds.items():
            if 1.5 <= odd_value <= 3.0:
                odds_bonus += 0.05
    
    return min(avg_confidence + confidence_bonus + odds_bonus, 1.0)

# API Endpoints
@app.get("/health")
def health():
    """Health check endpoint"""
    return {
        "status": "ok",
        "models_loaded": True,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/predict")
def predict_single(fixture: FixtureFeatures):
    """Predict single fixture"""
    try:
        features_df = extract_features(fixture.features)
        predictions = make_predictions(features_df)
        
        return {
            "success": True,
            "fixture_id": fixture.fixture_id,
            "home_team": fixture.home_team,
            "away_team": fixture.away_team,
            "predictions": predictions,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error predicting fixture {fixture.fixture_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predictions")
def predict_batch(request: PredictionRequest):
    """Batch prediction for multiple fixtures"""
    results = []
    
    for fixture in request.fixtures:
        try:
            features_df = extract_features(fixture.features)
            predictions = make_predictions(features_df)
            
            results.append({
                "fixture_id": fixture.fixture_id,
                "home_team": fixture.home_team,
                "away_team": fixture.away_team,
                "league_id": fixture.league_id,
                "league_name": fixture.league_name,
                "date": fixture.date,
                "predictions": predictions,
                "odds": fixture.odds
            })
        except Exception as e:
            logger.error(f"Error predicting fixture {fixture.fixture_id}: {e}")
            results.append({
                "fixture_id": fixture.fixture_id,
                "error": str(e)
            })
    
    return {
        "success": True,
        "count": len(results),
        "predictions": results,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/golden-bets")
def get_golden_bets(request: PredictionRequest, min_confidence: float = 0.75):
    """Get golden bets (high confidence predictions)"""
    golden_bets = []
    
    for fixture in request.fixtures:
        try:
            features_df = extract_features(fixture.features)
            predictions = make_predictions(features_df)
            
            # Calculate golden bet score
            score = calculate_golden_bet_score(predictions, fixture.odds)
            
            # Filter by minimum confidence
            if score >= min_confidence:
                golden_bets.append({
                    "fixture_id": fixture.fixture_id,
                    "home_team": fixture.home_team,
                    "away_team": fixture.away_team,
                    "league_name": fixture.league_name,
                    "date": fixture.date,
                    "predictions": predictions,
                    "golden_score": score,
                    "odds": fixture.odds
                })
        except Exception as e:
            logger.error(f"Error processing golden bet for fixture {fixture.fixture_id}: {e}")
    
    # Sort by golden score
    golden_bets.sort(key=lambda x: x["golden_score"], reverse=True)
    
    return {
        "success": True,
        "count": len(golden_bets),
        "data": golden_bets,
        "min_confidence": min_confidence,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/value-bets")
def get_value_bets(request: PredictionRequest, min_edge: float = 0.05):
    """Get value bets (predictions with positive expected value)"""
    value_bets = []
    
    for fixture in request.fixtures:
        try:
            if not fixture.odds:
                continue
                
            features_df = extract_features(fixture.features)
            predictions = make_predictions(features_df)
            
            # Calculate value for each market
            for market, pred_data in predictions.items():
                if market in fixture.odds:
                    odd = fixture.odds[market]
                    probability = pred_data["probability"]
                    
                    # Expected value = (probability * odd) - 1
                    expected_value = (probability * odd) - 1
                    
                    if expected_value >= min_edge:
                        value_bets.append({
                            "fixture_id": fixture.fixture_id,
                            "home_team": fixture.home_team,
                            "away_team": fixture.away_team,
                            "league_name": fixture.league_name,
                            "date": fixture.date,
                            "market": market,
                            "prediction": pred_data,
                            "odd": odd,
                            "expected_value": expected_value,
                            "edge": expected_value
                        })
        except Exception as e:
            logger.error(f"Error processing value bet for fixture {fixture.fixture_id}: {e}")
    
    # Sort by expected value
    value_bets.sort(key=lambda x: x["expected_value"], reverse=True)
    
    return {
        "success": True,
        "count": len(value_bets),
        "data": value_bets,
        "min_edge": min_edge,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/")
def root():
    """Root endpoint with API info"""
    return {
        "name": "Footy Oracle ML API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "predict": "/predict (POST)",
            "predictions": "/predictions (POST)",
            "golden_bets": "/golden-bets (POST)",
            "value_bets": "/value-bets (POST)"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
