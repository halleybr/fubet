#!/usr/bin/env python3
"""
Daily predictions script for GitHub Actions
Generates predictions.json, golden_bets.json, value_bets.json, betbuilder.json
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Cloud-compatible paths (relative to repo root)
REPO_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = REPO_ROOT / "footy_oracle_v2" / "models"
OUTPUT_DIR = REPO_ROOT / "shared" / "ml_outputs"
BETBUILDER_SCRIPT = REPO_ROOT / "footy_oracle_v2" / "scripts" / "generate_betbuilder.py"


def generate_mock_predictions():
    """Generate mock predictions for testing"""
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    
    predictions = {
        "generated_at": today.isoformat(),
        "version": "v27",
        "predictions": [
            {
                "fixture_id": 12345,
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "kickoff": tomorrow.replace(hour=15, minute=0).isoformat(),
                "league": "Premier_League",
                "predicted_outcome": "home_win",
                "probabilities": {
                    "home_win": 0.65,
                    "draw": 0.20,
                    "away_win": 0.15,
                    "over25": 0.82,
                    "btts": 0.78,
                    "corners_over95": 0.71,
                    "cards_over35": 0.76
                },
                "confidence": 0.82
            },
            {
                "fixture_id": 12346,
                "home_team": "Manchester United",
                "away_team": "Liverpool",
                "kickoff": tomorrow.replace(hour=17, minute=30).isoformat(),
                "league": "Premier_League",
                "predicted_outcome": "away_win",
                "probabilities": {
                    "home_win": 0.25,
                    "draw": 0.30,
                    "away_win": 0.45,
                    "over25": 0.81,
                    "btts": 0.79,
                    "corners_over95": 0.68,
                    "cards_over35": 0.72
                },
                "confidence": 0.75
            },
            {
                "fixture_id": 12347,
                "home_team": "Manchester City",
                "away_team": "Tottenham",
                "kickoff": tomorrow.replace(hour=20, minute=0).isoformat(),
                "league": "Premier_League",
                "predicted_outcome": "home_win",
                "probabilities": {
                    "home_win": 0.70,
                    "draw": 0.18,
                    "away_win": 0.12,
                    "over25": 0.85,
                    "btts": 0.76,
                    "corners_over95": 0.80,
                    "cards_over35": 0.77
                },
                "confidence": 0.88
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
                "league": "Premier_League",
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
                "league": "Premier_League",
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


def run_betbuilder_generation():
    """Run the betbuilder generation script"""
    print("\n🎰 Running betbuilder generation...")
    
    try:
        result = subprocess.run(
            [sys.executable, str(BETBUILDER_SCRIPT)],
            capture_output=True,
            text=True,
            check=True
        )
        print(result.stdout)
        if result.stderr:
            print("Warnings:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Betbuilder generation failed: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error running betbuilder: {e}")
        return False


def main():
    print("🚀 Starting daily predictions generation...")
    print(f"📁 Repository root: {REPO_ROOT}")
    print(f"🤖 Models directory: {MODELS_DIR}")
    print(f"📤 Output directory: {OUTPUT_DIR}")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✅ Created output directory: {OUTPUT_DIR}")
    
    # Generate predictions
    print("\n🔮 Generating predictions...")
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
    
    # Generate betbuilder (runs after predictions are saved)
    betbuilder_success = run_betbuilder_generation()
    
    print("\n" + "="*60)
    print("🎉 Daily predictions completed successfully!")
    print(f"📊 Generated {len(predictions['predictions'])} predictions")
    print(f"⭐ Generated {len(golden_bets['golden_bets'])} golden bets")
    print(f"💎 Generated {len(value_bets['value_bets'])} value bets")
    
    if betbuilder_success:
        betbuilder_file = OUTPUT_DIR / "betbuilder.json"
        if betbuilder_file.exists():
            with open(betbuilder_file, 'r') as f:
                betbuilder_data = json.load(f)
                if betbuilder_data and "fixture_id" in betbuilder_data:
                    print(f"🎰 Generated Premium Betbuilder: {betbuilder_data['home']} vs {betbuilder_data['away']}")
                else:
                    print("🎰 No betbuilder today (no fixtures met criteria)")
        else:
            print("⚠️  Betbuilder file not found")
    else:
        print("⚠️  Betbuilder generation encountered issues")
    
    print("="*60)


if __name__ == "__main__":
    main()
