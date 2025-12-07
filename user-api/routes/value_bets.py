"""
Value Bets API Routes
Endpoint for retrieving value betting opportunities
"""
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import sys
import os

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

# TODO: Import actual Value Bets predictor when available
# from value_bets_ai import ValueBetsPredictor

router = APIRouter(prefix="/api/v1/predictions", tags=["Value Bets"])

@router.post("/value-bets")
async def get_value_bets(request: Dict[str, Any]):
    """
    Get Value Bets predictions (bets with positive expected value)
    
    Request body:
    {
        "matches": [
            {
                "id": "12345",
                "home_team": "Team A",
                "away_team": "Team B",
                "date": "2025-12-07T14:00:00Z",
                "stats": {
                    "home_goals_avg": 1.5,
                    "away_goals_avg": 1.2,
                    "home_cards_avg": 2.0,
                    "away_cards_avg": 1.8,
                    "home_corners_avg": 5.0,
                    "away_corners_avg": 4.5
                },
                "odds": {
                    "goals_over_2_5": 1.85,
                    "goals_under_2_5": 2.10,
                    "cards_over_3_5": 2.20,
                    "cards_under_3_5": 1.75,
                    "corners_over_9_5": 1.95,
                    "corners_under_9_5": 1.90,
                    "btts_yes": 1.70,
                    "btts_no": 2.25
                }
            }
        ]
    }
    
    Response:
    {
        "value_bets": [
            {
                "match_id": "12345",
                "home_team": "Team A",
                "away_team": "Team B",
                "league": "Premier League",
                "market": "goals_over_2_5",
                "prediction": "Over 2.5",
                "confidence": 0.72,
                "model_probability": 0.72,
                "bookmaker_odds": 1.85,
                "expected_value": 0.332,
                "reasoning": "Strong attacking teams with high scoring averages"
            }
        ],
        "total_analyzed": 15,
        "value_bets_found": 5,
        "timestamp": "2025-12-07T04:20:00Z"
    }
    """
    try:
        matches = request.get('matches', [])
        
        if not matches:
            raise HTTPException(status_code=400, detail="No matches provided")
        
        # TODO: Replace with actual Value Bets predictor
        # For now, return mock data structure
        value_bets = []
        
        for match in matches[:5]:  # Limit to 5 for demo
            # Mock value bet calculation
            # In production, this would use the actual ML models
            value_bet = {
                "match_id": match.get('id', ''),
                "home_team": match.get('home_team', ''),
                "away_team": match.get('away_team', ''),
                "league": "Unknown",  # Would come from match data
                "market": "goals_over_2_5",
                "prediction": "Over 2.5 Goals",
                "confidence": 0.68,
                "model_probability": 0.68,
                "bookmaker_odds": match.get('odds', {}).get('goals_over_2_5', 1.85),
                "expected_value": 0.258,  # (probability * odds) - 1
                "reasoning": "Model predicts higher probability than implied by bookmaker odds"
            }
            
            # Only include if positive expected value
            if value_bet["expected_value"] > 0:
                value_bets.append(value_bet)
        
        return {
            "value_bets": value_bets,
            "total_analyzed": len(matches),
            "value_bets_found": len(value_bets),
            "timestamp": request.get('timestamp', None)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Value Bets prediction failed: {str(e)}")

@router.get("/value-bets/config")
async def get_value_bets_config():
    """
    Get current Value Bets configuration
    
    Response:
    {
        "min_expected_value": 0.05,
        "min_confidence": 0.60,
        "max_daily_picks": 10
    }
    """
    return {
        "min_expected_value": 0.05,
        "min_confidence": 0.60,
        "max_daily_picks": 10,
        "kelly_fraction": 0.25
    }
