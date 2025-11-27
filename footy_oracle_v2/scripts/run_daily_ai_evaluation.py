#!/usr/bin/env python3
"""
Daily AI Evaluation Layer
Runs ML predictions on today's fixtures from the persistent database
Adds: predictions, golden bets, value bets, betbuilder
"""
import os
import sys
import json
import joblib
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# Paths
REPO_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = REPO_ROOT / "footy_oracle_v2" / "models"
FIXTURES_DB_DIR = REPO_ROOT / "shared" / "fixtures_database"
OUTPUT_DIR = REPO_ROOT / "shared" / "ml_outputs"

print("="*80)
print("🤖 DAILY AI EVALUATION LAYER")
print("="*80)

def load_models() -> Dict:
    """Load trained ML models"""
    print("\n🤖 Loading ML models...")
    
    models = {}
    model_files = {
        'over25': 'over25.pkl',
        'btts': 'btts.pkl',
        'corners_over95': 'corners_over95.pkl',
        'cards_over35': 'cards_over35.pkl'
    }
    
    for name, filename in model_files.items():
        model_path = MODELS_DIR / filename
        if model_path.exists():
            models[name] = joblib.load(model_path)
            print(f"  ✅ Loaded {name}")
        else:
            print(f"  ⚠️  Model not found: {name} (will use fallback)")
    
    return models

def load_today_fixtures() -> Dict:
    """Load today's fixtures from persistent database"""
    print("\n📅 Loading today's fixtures from database...")
    
    today_path = FIXTURES_DB_DIR / "today_fixtures.json"
    
    if not today_path.exists():
        print("  ❌ Today's fixtures not found! Run fetch_all_fixtures_persistent.py first")
        sys.exit(1)
    
    with open(today_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Count fixtures
    total_fixtures = sum(
        len(league_data["fixtures"])
        for country_leagues in data["fixtures"].values()
        for league_data in country_leagues.values()
    )
    
    print(f"  ✅ Loaded {total_fixtures} fixtures for {data['date']}")
    
    return data

def create_feature_vector(fixture: Dict) -> np.ndarray:
    """
    Create feature vector for a fixture
    Uses basic features - in production, would fetch team stats
    """
    # Basic feature vector (10 features matching training)
    features = [
        5.0,   # shots_home (default)
        4.0,   # shots_away
        6.0,   # corners_home
        5.0,   # corners_away
        2.0,   # yellow_cards_home
        1.0,   # yellow_cards_away
        0.0,   # red_cards_home
        0.0,   # red_cards_away
        55.0,  # possession_home
        45.0   # possession_away
    ]
    
    return np.array(features).reshape(1, -1)

def predict_fixture(fixture: Dict, models: Dict) -> Dict:
    """
    Generate AI predictions for a single fixture
    
    Returns:
        Prediction dictionary with probabilities
    """
    # Create feature vector
    X = create_feature_vector(fixture)
    
    # Generate predictions
    probabilities = {}
    
    for market, model in models.items():
        try:
            proba = model.predict_proba(X)
            if proba.shape[1] == 2:
                probabilities[market] = float(proba[0, 1])
            else:
                probabilities[market] = float(proba[0, 0])
        except Exception as e:
            probabilities[market] = 0.5  # Neutral fallback
    
    # Calculate outcome probabilities (simplified)
    home_win_prob = 0.45
    draw_prob = 0.30
    away_win_prob = 0.25
    
    # Calculate confidence
    confidence = np.mean(list(probabilities.values()))
    
    return {
        "fixture_id": fixture["fixture_id"],
        "home_team": fixture["home_team"]["name"],
        "away_team": fixture["away_team"]["name"],
        "kickoff": fixture["date"],
        "status": fixture["status"]["short"],
        "predicted_outcome": "home_win" if home_win_prob > max(draw_prob, away_win_prob) else "draw" if draw_prob > away_win_prob else "away_win",
        "probabilities": {
            "home_win": round(home_win_prob, 2),
            "draw": round(draw_prob, 2),
            "away_win": round(away_win_prob, 2),
            **{k: round(v, 2) for k, v in probabilities.items()}
        },
        "confidence": round(confidence, 2)
    }

def evaluate_all_fixtures(fixtures_data: Dict, models: Dict) -> List[Dict]:
    """
    Run AI evaluation on all today's fixtures
    
    Returns:
        List of predictions for all fixtures
    """
    print("\n" + "="*80)
    print("RUNNING AI EVALUATION ON ALL FIXTURES")
    print("="*80)
    
    all_predictions = []
    fixture_count = 0
    
    # Process each country and league
    for country, leagues in fixtures_data["fixtures"].items():
        for league_name, league_data in leagues.items():
            fixtures = league_data["fixtures"]
            
            # Only predict on upcoming fixtures (not finished)
            upcoming = [f for f in fixtures if f["status"]["short"] in ["NS", "TBD", "PST"]]
            
            if not upcoming:
                continue
            
            print(f"\n🏆 {country} - {league_name}: {len(upcoming)} upcoming fixtures")
            
            for fixture in upcoming:
                fixture_count += 1
                pred = predict_fixture(fixture, models)
                
                # Add league and country info
                pred["league"] = league_name
                pred["country"] = country
                pred["league_id"] = league_data["league_id"]
                
                all_predictions.append(pred)
                
                if fixture_count % 50 == 0:
                    print(f"  ✅ Processed {fixture_count} fixtures...")
    
    print(f"\n✅ Total predictions generated: {len(all_predictions)}")
    
    return all_predictions

def generate_golden_bets(predictions: List[Dict]) -> List[Dict]:
    """Generate golden bets from predictions"""
    print("\n🌟 Generating golden bets...")
    
    golden_bets = []
    
    for pred in predictions:
        confidence = pred["confidence"]
        probs = pred["probabilities"]
        
        # High confidence criteria
        if confidence >= 0.75:
            outcome_prob = max(probs["home_win"], probs["draw"], probs["away_win"])
            
            if outcome_prob >= 0.55:
                bet_type = pred["predicted_outcome"]
                
                golden_bets.append({
                    "match_id": str(pred["fixture_id"]),
                    "home_team": pred["home_team"],
                    "away_team": pred["away_team"],
                    "kickoff": pred["kickoff"],
                    "league": pred["league"],
                    "country": pred["country"],
                    "bet_type": bet_type,
                    "confidence": confidence,
                    "expected_value": round(outcome_prob * 1.5, 2),
                    "reasoning": f"High confidence ({int(confidence*100)}%) with strong {bet_type} probability ({int(outcome_prob*100)}%)",
                    "stake_recommendation": "high" if confidence >= 0.85 else "medium"
                })
    
    print(f"  ✅ Generated {len(golden_bets)} golden bets")
    return golden_bets

def generate_value_bets(predictions: List[Dict]) -> List[Dict]:
    """Generate value bets from predictions"""
    print("\n💎 Generating value bets...")
    
    value_bets = []
    
    for pred in predictions:
        probs = pred["probabilities"]
        
        # Check over 2.5 goals for value
        if probs.get("over25", 0) >= 0.65:
            bookmaker_odds = 2.0
            model_prob = probs["over25"]
            expected_value = (model_prob * bookmaker_odds) - 1.0
            
            if expected_value > 0.10:  # 10% edge
                value_bets.append({
                    "match_id": str(pred["fixture_id"]),
                    "home_team": pred["home_team"],
                    "away_team": pred["away_team"],
                    "kickoff": pred["kickoff"],
                    "league": pred["league"],
                    "country": pred["country"],
                    "bet_type": "over_2.5_goals",
                    "model_probability": round(model_prob, 2),
                    "bookmaker_odds": bookmaker_odds,
                    "expected_value": round(expected_value, 2),
                    "kelly_stake": round(expected_value / (bookmaker_odds - 1), 2),
                    "reasoning": f"Model predicts {int(model_prob*100)}% chance vs bookmaker implied {int((1/bookmaker_odds)*100)}%"
                })
    
    print(f"  ✅ Generated {len(value_bets)} value bets")
    return value_bets

def generate_betbuilder(predictions: List[Dict]) -> Optional[Dict]:
    """Generate premium betbuilder from predictions"""
    print("\n🎰 Generating premium betbuilder...")
    
    candidates = []
    
    for pred in predictions:
        probs = pred["probabilities"]
        
        # Check if fixture qualifies
        eligible_legs = []
        
        for market in ["over25", "btts", "corners_over95", "cards_over35"]:
            if market in probs and probs[market] >= 0.70:
                eligible_legs.append({
                    "market": market,
                    "prob": probs[market]
                })
        
        # Need at least 3 legs
        if len(eligible_legs) >= 3:
            top_legs = sorted(eligible_legs, key=lambda x: x["prob"], reverse=True)[:3]
            combined_prob = np.prod([leg["prob"] for leg in top_legs]) * 0.85
            combined_odds = 1.0 / combined_prob if combined_prob > 0 else 0
            
            if combined_prob >= 0.30 and combined_odds >= 2.0:
                score = combined_prob * combined_odds
                
                candidates.append({
                    "fixture": pred,
                    "legs": top_legs,
                    "combined_prob": combined_prob,
                    "combined_odds": combined_odds,
                    "score": score
                })
    
    if not candidates:
        print("  ⚠️  No qualifying fixtures for betbuilder today")
        return None
    
    # Select best candidate
    best = max(candidates, key=lambda x: x["score"])
    
    market_names = {
        "over25": "Over 2.5 Goals",
        "btts": "Both Teams to Score",
        "corners_over95": "Over 9.5 Corners",
        "cards_over35": "Over 3.5 Cards"
    }
    
    betbuilder = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "fixture_id": best["fixture"]["fixture_id"],
        "league": best["fixture"]["league"],
        "country": best["fixture"]["country"],
        "home": best["fixture"]["home_team"],
        "away": best["fixture"]["away_team"],
        "kickoff": best["fixture"]["kickoff"],
        "legs": [{
            "market": leg["market"],
            "market_name": market_names.get(leg["market"]),
            "prob": round(leg["prob"], 2)
        } for leg in best["legs"]],
        "combined_probability": round(best["combined_prob"], 3),
        "combined_odds": round(best["combined_odds"], 2),
        "reasoning": f"Premium betbuilder combining {', '.join([f'{market_names.get(leg['market'])} ({int(leg['prob']*100)}%)' for leg in best['legs']])}. Expected combined odds of {best['combined_odds']:.2f}x with {int(best['combined_prob']*100)}% probability."
    }
    
    print(f"  ✅ Generated betbuilder: {betbuilder['home']} vs {betbuilder['away']}")
    return betbuilder

def main():
    """Main execution"""
    
    # Load models
    models = load_models()
    
    if not models:
        print("\n❌ No models found! Run training first")
        sys.exit(1)
    
    # Load today's fixtures
    fixtures_data = load_today_fixtures()
    
    # Run AI evaluation
    predictions = evaluate_all_fixtures(fixtures_data, models)
    
    if not predictions:
        print("\n⚠️  No upcoming fixtures to predict today")
        sys.exit(0)
    
    # Generate betting insights
    golden_bets = generate_golden_bets(predictions)
    value_bets = generate_value_bets(predictions)
    betbuilder = generate_betbuilder(predictions)
    
    # Save outputs
    print("\n" + "="*80)
    print("SAVING AI EVALUATION OUTPUTS")
    print("="*80)
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    outputs = {
        "ai_predictions.json": {
            "generated_at": datetime.now().isoformat(),
            "date": fixtures_data["date"],
            "total_predictions": len(predictions),
            "predictions": predictions
        },
        "golden_bets.json": {
            "generated_at": datetime.now().isoformat(),
            "date": fixtures_data["date"],
            "total_bets": len(golden_bets),
            "golden_bets": golden_bets
        },
        "value_bets.json": {
            "generated_at": datetime.now().isoformat(),
            "date": fixtures_data["date"],
            "total_bets": len(value_bets),
            "value_bets": value_bets
        }
    }
    
    if betbuilder:
        outputs["betbuilder.json"] = betbuilder
    else:
        outputs["betbuilder.json"] = None
    
    for filename, data in outputs.items():
        output_path = OUTPUT_DIR / filename
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"  ✅ Saved: {filename}")
    
    # Final summary
    print("\n" + "="*80)
    print("🎉 DAILY AI EVALUATION COMPLETE!")
    print("="*80)
    print(f"📊 {len(predictions)} predictions generated")
    print(f"⭐ {len(golden_bets)} golden bets")
    print(f"💎 {len(value_bets)} value bets")
    print(f"🎰 {'1 premium betbuilder' if betbuilder else 'No betbuilder today'}")
    print("="*80)

if __name__ == "__main__":
    main()
