#!/usr/bin/env python3
"""
Daily predictions script for GitHub Actions
Generates predictions.json, golden_bets.json, value_bets.json
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

# Cloud-compatible paths (relative to repo root)
REPO_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = REPO_ROOT / "footy_oracle_v2" / "models"
OUTPUT_DIR = REPO_ROOT / "shared" / "ml_outputs"


def generate_mock_predictions():
    """Generate mock predictions for testing"""
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    
    predictions = {
        "generated_at": today.isoformat(),
        "version": "v27",
        "predictions": [
            {
                "match_id": "12345",
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "kickoff": tomorrow.replace(hour=15, minute=0).isoformat(),
                "league": "Premier League",
                "predicted_outcome": "home_win",
                "probabilities": {
                    "home_win": 0.65,
                    "draw": 0.20,
                    "away_win": 0.15
                },
                "confidence": 0.82,
                "over_2_5_goals": {
                    "probability": 0.72,
                    "prediction": True
                },
                "btts": {
                    "probability": 0.68,
                    "prediction": True
                }
            },
            {
                "match_id": "12346",
                "home_team": "Manchester United",
                "away_team": "Liverpool",
                "kickoff": tomorrow.replace(hour=17, minute=30).isoformat(),
                "league": "Premier League",
                "predicted_outcome": "away_win",
                "probabilities": {
                    "home_win": 0.25,
                    "draw": 0.30,
                    "away_win": 0.45
                },
                "confidence": 0.75,
                "over_2_5_goals": {
                    "probability": 0.81,
                    "prediction": True
                },
                "btts": {
                    "probability": 0.79,
                    "prediction": True
                }
            }
        ]
    }
    
    golden_bets = {
        "generated_at": today.isoformat(),
        "version": "v27",
        "golden_bets": [
            {
                "match_id": "12345",
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "kickoff": tomorrow.replace(hour=15, minute=0).isoformat(),
                "league": "Premier League",
                "bet_type": "home_win",
                "confidence": 0.89,
                "expected_value": 1.45,
                "reasoning": "Strong home form (5 wins in last 6) + Chelsea missing 3 key defenders",
                "stake_recommendation": "high"
            }
        ]
    }
    
    value_bets = {
        "generated_at": today.isoformat(),
        "version": "v27",
        "value_bets": [
            {
                "match_id": "12346",
                "home_team": "Manchester United",
                "away_team": "Liverpool",
                "kickoff": tomorrow.replace(hour=17, minute=30).isoformat(),
                "league": "Premier League",
                "bet_type": "over_2.5_goals",
                "model_probability": 0.81,
                "bookmaker_odds": 2.10,
                "expected_value": 1.70,
                "kelly_stake": 0.12,
                "reasoning": "Both teams averaging 3.2 goals per game in last 5 matches"
            }
        ]
    }
    
    return predictions, golden_bets, value_bets


def main():
    print("🚀 Starting daily predictions generation...")
    print(f"📁 Repository root: {REPO_ROOT}")
    print(f"🤖 Models directory: {MODELS_DIR}")
    print(f"📤 Output directory: {OUTPUT_DIR}")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✅ Created output directory: {OUTPUT_DIR}")
    
    # Generate predictions
    print("🔮 Generating predictions...")
    predictions, golden_bets, value_bets = generate_mock_predictions()
    
    # Save outputs
    outputs = [
        ("predictions.json", predictions),
        ("golden_bets.json", golden_bets),
        ("value_bets.json", value_bets)
    ]
    
    for filename, data in outputs:
        output_path = OUTPUT_DIR / filename
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved: {output_path}")
    
    print("🎉 Daily predictions completed successfully!")
    print(f"📊 Generated {len(predictions['predictions'])} predictions")
    print(f"⭐ Generated {len(golden_bets['golden_bets'])} golden bets")
    print(f"💎 Generated {len(value_bets['value_bets'])} value bets")


if __name__ == "__main__":
    main()
