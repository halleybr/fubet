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

class BetBuilderMatch(BaseModel):
    id: str
    home_team: str
    away_team: str
    date: str
    league: str
    datetime: str
    stats: Dict[str, float]
    odds: Dict[str, float]

class BetBuilderRequest(BaseModel):
    matches: List[BetBuilderMatch]

# Helper functions
def extract_features(fixture_data: Dict[str, float]) -> pd.DataFrame:
    """Convert fixture features dict to DataFrame for model input"""
    return pd.DataFrame([fixture_data])

def extract_features_from_stats(stats: Dict[str, float]) -> Dict[str, float]:
    """Convert bet builder stats to ML features"""
    return {
        'home_goals_scored_avg': stats.get('home_goals_avg', 1.5),
        'home_goals_conceded_avg': 1.2,
        'away_goals_scored_avg': stats.get('away_goals_avg', 1.3),
        'away_goals_conceded_avg': 1.4,
        'home_btts_percentage': 0.5,
        'away_btts_percentage': 0.5,
        'home_over25_percentage': 0.5,
        'away_over25_percentage': 0.5,
        'home_corners_avg': stats.get('home_corners_avg', 5.0),
        'away_corners_avg': stats.get('away_corners_avg', 5.0),
        'home_cards_avg': stats.get('home_cards_avg', 2.5),
        'away_cards_avg': stats.get('away_cards_avg', 2.5),
        'home_form_points': 5,
        'away_form_points': 5,
        'is_home_favorite': 1,
        'league_id': 39,
    }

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

def calculate_bet_builder_score(predictions: Dict, odds: Dict) -> float:
    """Calculate bet builder score for multi-market selection"""
    # Get confidence for positive predictions only
    positive_preds = [
        pred for pred in predictions.values() 
        if pred["prediction"] == True
    ]
    
    if len(positive_preds) < 2:
        return 0.0
    
    # Average confidence of positive predictions
    avg_confidence = sum(p["confidence"] for p in positive_preds) / len(positive_preds)
    
    # Combined odds (multiply individual odds)
    combined_odds = 1.0
    for market, pred in predictions.items():
        if pred["prediction"] and market in odds:
            combined_odds *= odds.get(market, 1.5)
    
    # Score balances confidence and value
    # Prefer 2-3 markets with high confidence over 4 markets with lower confidence
    market_count_factor = min(len(positive_preds) / 3.0, 1.0)
    
    score = (avg_confidence * 0.7) + (min(combined_odds / 10, 1.0) * 0.3) * market_count_factor
    
    return score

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

@app.post("/api/v1/predictions/bet-builder-of-the-day")
def get_bet_builder_of_the_day(request: BetBuilderRequest):
    """Get Bet Builder of the Day - best multi-market opportunity"""
    try:
        logger.info(f"🎯 Bet Builder request for {len(request.matches)} matches")
        
        bet_builders = []
        
        for match in request.matches:
            try:
                # Extract features from match stats
                features = extract_features_from_stats(match.stats)
                features_df = extract_features(features)
                
                # Get predictions
                predictions = make_predictions(features_df)
                
                # Calculate bet builder score
                score = calculate_bet_builder_score(predictions, match.odds)
                
                if score > 0:
                    # Build markets list for positive predictions
                    markets = []
                    combined_odds = 1.0
                    combined_confidence = 0.0
                    
                    for market_key, pred in predictions.items():
                        if pred["prediction"]:
                            market_name = {
                                "over_25_goals": "Over 2.5 Goals",
                                "btts": "Both Teams to Score",
                                "corners_over_95": "Over 9.5 Corners",
                                "cards_over_35": "Over 3.5 Cards"
                            }.get(market_key, market_key)
                            
                            odd = match.odds.get(market_key.replace("_", ""), 1.85)
                            combined_odds *= odd
                            
                            markets.append({
                                "market": market_key,
                                "prediction": market_name,
                                "confidence": round(pred["confidence"] * 100, 1),
                                "odds": odd
                            })
                    
                    if markets:
                        combined_confidence = sum(m["confidence"] for m in markets) / len(markets)
                        
                        bet_builders.append({
                            "match_id": match.id,
                            "home_team": match.home_team,
                            "away_team": match.away_team,
                            "league": match.league,
                            "datetime": match.datetime,
                            "markets": markets,
                            "combined_confidence": round(combined_confidence, 1),
                            "combined_odds": round(combined_odds, 2),
                            "score": score,
                            "reasoning": f"High-confidence multi-market opportunity with {len(markets)} converging predictions"
                        })
            except Exception as e:
                logger.error(f"Error processing match {match.id}: {e}")
                continue
        
        if not bet_builders:
            return {
                "success": True,
                "bet_builder": None,
                "message": "No suitable bet builder found"
            }
        
        # Sort by score and get the best one
        bet_builders.sort(key=lambda x: x["score"], reverse=True)
        best_builder = bet_builders[0]
        
        # Remove score from response (internal metric)
        del best_builder["score"]
        
        logger.info(f"✅ Best Bet Builder: {best_builder['home_team']} vs {best_builder['away_team']}")
        
        return {
            "success": True,
            "bet_builder": best_builder,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Bet Builder error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
            "value_bets": "/value-bets (POST)",
            "bet_builder": "/api/v1/predictions/bet-builder-of-the-day (POST)"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
