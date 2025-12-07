"""
Bet Builder of the Day API Routes
Endpoint for finding the best multi-market bet builder opportunity
"""
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any, Optional
import sys
import os
from datetime import datetime

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from smart_bets_ai.predictor import SmartBetsPredictor

router = APIRouter(prefix="/api/v1/predictions", tags=["Bet Builder"])

# Configuration
BET_BUILDER_CONFIG = {
    "min_confidence": 0.75,  # 75% minimum confidence per market
    "min_markets": 3,        # Need at least 3 qualifying markets
    "markets": [
        "btts",              # Both Teams to Score
        "goals_over_2_5",    # Over 2.5 Goals
        "corners_over_9_5",  # Over 9.5 Corners
        "cards_over_3_5"     # Over 3.5 Cards
    ]
}

def analyze_bet_builder_potential(match: Dict[str, Any], predictions: Dict[str, float]) -> Optional[Dict[str, Any]]:
    """
    Analyze a single match for bet builder potential
    
    Args:
        match: Match data including teams, stats, odds
        predictions: ML model predictions for all markets
    
    Returns:
        Bet builder data if qualifying, None otherwise
    """
    qualifying_markets = []
    
    # Check each market against threshold
    for market in BET_BUILDER_CONFIG["markets"]:
        confidence = predictions.get(f"prob_{market}", 0.0)
        
        if confidence >= BET_BUILDER_CONFIG["min_confidence"]:
            qualifying_markets.append({
                "market": market,
                "prediction": get_market_label(market),
                "confidence": round(confidence * 100, 1),  # Convert to percentage
                "odds": match.get("odds", {}).get(market, None)
            })
    
    # Need at least min_markets qualifying markets
    if len(qualifying_markets) < BET_BUILDER_CONFIG["min_markets"]:
        return None
    
    # Calculate combined probability (average of qualifying markets)
    combined_confidence = sum(m["confidence"] for m in qualifying_markets) / len(qualifying_markets)
    
    # Calculate potential combined odds (multiply individual odds)
    combined_odds = 1.0
    for market in qualifying_markets:
        if market["odds"]:
            combined_odds *= market["odds"]
    
    return {
        "match_id": match.get("id", ""),
        "home_team": match.get("home_team", ""),
        "away_team": match.get("away_team", ""),
        "league": match.get("league", "Unknown"),
        "datetime": match.get("datetime", ""),
        "markets": qualifying_markets,
        "market_count": len(qualifying_markets),
        "combined_confidence": round(combined_confidence, 1),
        "combined_odds": round(combined_odds, 2) if combined_odds > 1.0 else None,
        "reasoning": f"{len(qualifying_markets)} markets with 75%+ confidence make this an excellent bet builder opportunity"
    }

def get_market_label(market: str) -> str:
    """Convert market key to readable label"""
    labels = {
        "btts": "Both Teams to Score - Yes",
        "goals_over_2_5": "Over 2.5 Goals",
        "corners_over_9_5": "Over 9.5 Corners",
        "cards_over_3_5": "Over 3.5 Cards"
    }
    return labels.get(market, market)

@router.post("/bet-builder-of-the-day")
async def get_bet_builder_of_the_day(request: Dict[str, Any]):
    """
    Get Bet Builder of the Day - the match with the most high-confidence markets
    
    Request body:
    {
        "matches": [
            {
                "id": "12345",
                "home_team": "Team A",
                "away_team": "Team B",
                "league": "Premier League",
                "datetime": "2025-12-07T15:00:00Z",
                "stats": {
                    "home_goals_avg": 1.8,
                    "away_goals_avg": 1.5,
                    "home_cards_avg": 2.2,
                    "away_cards_avg": 2.0,
                    "home_corners_avg": 5.5,
                    "away_corners_avg": 5.0
                },
                "odds": {
                    "btts": 1.70,
                    "goals_over_2_5": 1.85,
                    "corners_over_9_5": 1.95,
                    "cards_over_3_5": 2.20
                }
            }
        ]
    }
    
    Response:
    {
        "bet_builder": {
            "match_id": "12345",
            "home_team": "Team A",
            "away_team": "Team B",
            "league": "Premier League",
            "datetime": "2025-12-07T15:00:00Z",
            "markets": [
                {
                    "market": "btts",
                    "prediction": "Both Teams to Score - Yes",
                    "confidence": 78.5,
                    "odds": 1.70
                },
                {
                    "market": "corners_over_9_5",
                    "prediction": "Over 9.5 Corners",
                    "confidence": 82.3,
                    "odds": 1.95
                },
                {
                    "market": "cards_over_3_5",
                    "prediction": "Over 3.5 Cards",
                    "confidence": 88.1,
                    "odds": 2.20
                }
            ],
            "market_count": 3,
            "combined_confidence": 82.9,
            "combined_odds": 7.29,
            "reasoning": "3 markets with 75%+ confidence make this an excellent bet builder opportunity"
        },
        "total_analyzed": 15,
        "candidates_found": 3,
        "timestamp": "2025-12-07T05:00:00Z"
    }
    
    Or if no qualifying bet builders:
    {
        "bet_builder": null,
        "message": "No bet builder opportunities found today. No matches had 3+ markets with 75%+ confidence.",
        "total_analyzed": 15,
        "candidates_found": 0,
        "timestamp": "2025-12-07T05:00:00Z"
    }
    """
    try:
        matches = request.get('matches', [])
        
        if not matches:
            raise HTTPException(status_code=400, detail="No matches provided")
        
        # Initialize predictor
        predictor = SmartBetsPredictor()
        
        # Analyze all matches for bet builder potential
        candidates = []
        
        for match in matches:
            # Get ML predictions for this match
            predictions = predictor.predict_single_match(match)
            
            # Check if this match qualifies as a bet builder
            bet_builder = analyze_bet_builder_potential(match, predictions)
            
            if bet_builder:
                candidates.append(bet_builder)
        
        # Select the best bet builder (highest combined confidence)
        best_bet_builder = None
        if candidates:
            best_bet_builder = max(candidates, key=lambda x: x["combined_confidence"])
        
        # Prepare response
        if best_bet_builder:
            return {
                "bet_builder": best_bet_builder,
                "total_analyzed": len(matches),
                "candidates_found": len(candidates),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        else:
            return {
                "bet_builder": None,
                "message": "No bet builder opportunities found today. No matches had 3+ markets with 75%+ confidence.",
                "total_analyzed": len(matches),
                "candidates_found": 0,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Bet Builder analysis failed: {str(e)}"
        )

@router.get("/bet-builder-of-the-day/config")
async def get_bet_builder_config():
    """
    Get current Bet Builder configuration
    
    Response:
    {
        "min_confidence": 0.75,
        "min_markets": 3,
        "available_markets": [
            "btts",
            "goals_over_2_5",
            "corners_over_9_5",
            "cards_over_3_5"
        ]
    }
    """
    return {
        "min_confidence": BET_BUILDER_CONFIG["min_confidence"],
        "min_markets": BET_BUILDER_CONFIG["min_markets"],
        "available_markets": BET_BUILDER_CONFIG["markets"],
        "description": "Finds matches with 3+ markets having 75%+ confidence"
    }
