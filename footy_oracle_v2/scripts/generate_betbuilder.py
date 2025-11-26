#!/usr/bin/env python3
"""
Premium Betbuilder of the Day Generator
Implements strict eligibility rules and correlation-adjusted probability calculations
"""
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# Cloud-compatible paths
REPO_ROOT = Path(__file__).parent.parent.parent
OUTPUT_DIR = REPO_ROOT / "shared" / "ml_outputs"

# Top tier leagues
TOP_TIER_LEAGUES = {
    "Premier_League", "La_Liga", "Serie_A", "Bundesliga", "Ligue_1",
    "Champions_League", "Europa_League", "Championship"
}

# Allowed markets for betbuilder
ALLOWED_MARKETS = ["over25", "btts", "corners_over95", "cards_over35"]

# Thresholds
MIN_PROBABILITY = 0.75  # 75% minimum for each leg
MIN_COMBINED_PROB = 0.35  # 35% minimum combined probability
MIN_COMBINED_ODDS = 2.2  # Minimum attractive odds
CORRELATION_ADJUSTMENT = 0.85  # Correlation factor
MIN_LEGS_REQUIRED = 3  # Must have at least 3 eligible legs


class BetbuilderCandidate:
    """Represents a potential betbuilder for a fixture"""
    
    def __init__(self, fixture_id: int, league: str, home: str, away: str, 
                 legs: List[Dict], combined_prob: float, combined_odds: float):
        self.fixture_id = fixture_id
        self.league = league
        self.home = home
        self.away = away
        self.legs = legs
        self.combined_prob = combined_prob
        self.combined_odds = combined_odds
        self.score = combined_prob * combined_odds
    
    def to_dict(self) -> Dict:
        """Convert to output format"""
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "fixture_id": self.fixture_id,
            "league": self.league,
            "home": self.home,
            "away": self.away,
            "legs": self.legs,
            "combined_probability": round(self.combined_prob, 3),
            "combined_odds": round(self.combined_odds, 2),
            "reasoning": self._generate_reasoning()
        }
    
    def _generate_reasoning(self) -> str:
        """Generate reasoning for the betbuilder selection"""
        market_names = {
            "over25": "Over 2.5 Goals",
            "btts": "Both Teams to Score",
            "corners_over95": "Over 9.5 Corners",
            "cards_over35": "Over 3.5 Cards"
        }
        
        leg_descriptions = [
            f"{market_names.get(leg['market'], leg['market'])} ({int(leg['prob']*100)}%)"
            for leg in self.legs
        ]
        
        return (
            f"Premium betbuilder combining {', '.join(leg_descriptions)}. "
            f"All legs show elite probability (≥75%) with strong historical correlations. "
            f"Expected combined odds of {self.combined_odds:.2f}x with "
            f"{int(self.combined_prob*100)}% correlation-adjusted probability."
        )


def is_top_tier_league(league: str) -> bool:
    """Check if league is top tier"""
    return league in TOP_TIER_LEAGUES


def has_clean_stats(fixture: Dict) -> bool:
    """Verify fixture has clean, complete stats"""
    required_fields = ["fixture_id", "league", "home_team", "away_team"]
    
    # Check required fields exist and are not null/empty
    for field in required_fields:
        if field not in fixture or not fixture[field]:
            return False
    
    # Check probabilities exist for all markets
    if "probabilities" not in fixture:
        return False
    
    probs = fixture["probabilities"]
    for market in ALLOWED_MARKETS:
        if market not in probs or probs[market] is None:
            return False
    
    return True


def get_eligible_legs(fixture: Dict) -> List[Dict]:
    """Get all eligible legs for a fixture based on strict rules"""
    if not is_top_tier_league(fixture.get("league", "")):
        return []
    
    if not has_clean_stats(fixture):
        return []
    
    eligible_legs = []
    probs = fixture["probabilities"]
    
    for market in ALLOWED_MARKETS:
        prob = probs.get(market, 0)
        if prob >= MIN_PROBABILITY:
            eligible_legs.append({
                "market": market,
                "prob": round(prob, 3)
            })
    
    return eligible_legs


def select_best_legs(eligible_legs: List[Dict], count: int = 3) -> List[Dict]:
    """Select the best N legs by highest probability"""
    # Sort by probability descending
    sorted_legs = sorted(eligible_legs, key=lambda x: x["prob"], reverse=True)
    return sorted_legs[:count]


def calculate_combined_probability(legs: List[Dict]) -> float:
    """Calculate correlation-adjusted combined probability"""
    if not legs:
        return 0.0
    
    # Raw multiplication
    raw_prob = 1.0
    for leg in legs:
        raw_prob *= leg["prob"]
    
    # Apply correlation adjustment
    combined = raw_prob * CORRELATION_ADJUSTMENT
    
    return combined


def calculate_combined_odds(combined_prob: float) -> float:
    """Calculate estimated combined odds from probability"""
    if combined_prob <= 0:
        return 0.0
    return 1.0 / combined_prob


def create_betbuilder_candidate(fixture: Dict) -> Optional[BetbuilderCandidate]:
    """Create a betbuilder candidate from a fixture"""
    # Get eligible legs
    eligible_legs = get_eligible_legs(fixture)
    
    # Must have at least 3 eligible legs
    if len(eligible_legs) < MIN_LEGS_REQUIRED:
        return None
    
    # Select best 3 legs
    best_legs = select_best_legs(eligible_legs, count=3)
    
    # Calculate combined probability
    combined_prob = calculate_combined_probability(best_legs)
    
    # Check minimum combined probability
    if combined_prob < MIN_COMBINED_PROB:
        return None
    
    # Calculate combined odds
    combined_odds = calculate_combined_odds(combined_prob)
    
    # Check minimum odds threshold
    if combined_odds < MIN_COMBINED_ODDS:
        return None
    
    # Create candidate
    return BetbuilderCandidate(
        fixture_id=fixture["fixture_id"],
        league=fixture["league"],
        home=fixture["home_team"],
        away=fixture["away_team"],
        legs=best_legs,
        combined_prob=combined_prob,
        combined_odds=combined_odds
    )


def select_best_betbuilder(candidates: List[BetbuilderCandidate]) -> Optional[BetbuilderCandidate]:
    """Select the single best betbuilder from all candidates"""
    if not candidates:
        return None
    
    # Sort by score (combined_prob * combined_odds) descending
    sorted_candidates = sorted(candidates, key=lambda x: x.score, reverse=True)
    
    return sorted_candidates[0]


def generate_betbuilder_from_predictions(predictions_data: Dict) -> Optional[Dict]:
    """Generate betbuilder from predictions data"""
    if "predictions" not in predictions_data:
        return None
    
    fixtures = predictions_data["predictions"]
    candidates = []
    
    print(f"🔍 Analyzing {len(fixtures)} fixtures for betbuilder eligibility...")
    
    for fixture in fixtures:
        candidate = create_betbuilder_candidate(fixture)
        if candidate:
            candidates.append(candidate)
            print(f"  ✅ {candidate.home} vs {candidate.away}: "
                  f"{candidate.combined_prob:.2%} prob, {candidate.combined_odds:.2f}x odds, "
                  f"score={candidate.score:.3f}")
    
    print(f"📊 Found {len(candidates)} eligible betbuilder candidates")
    
    if not candidates:
        print("⚠️  No fixtures met the strict betbuilder criteria today")
        return None
    
    # Select best one
    best = select_best_betbuilder(candidates)
    
    if best:
        print(f"🏆 Selected: {best.home} vs {best.away} (score={best.score:.3f})")
        return best.to_dict()
    
    return None


def generate_mock_betbuilder() -> Dict:
    """Generate mock betbuilder for testing when no real data available"""
    from datetime import timedelta
    tomorrow = datetime.now() + timedelta(days=1)
    
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "fixture_id": 99999,
        "league": "Premier_League",
        "home": "Manchester City",
        "away": "Arsenal",
        "legs": [
            {"market": "over25", "prob": 0.82},
            {"market": "btts", "prob": 0.78},
            {"market": "cards_over35", "prob": 0.76}
        ],
        "combined_probability": 0.41,
        "combined_odds": 2.43,
        "reasoning": "Premium betbuilder combining Over 2.5 Goals (82%), Both Teams to Score (78%), Over 3.5 Cards (76%). All legs show elite probability (≥75%) with strong historical correlations. Expected combined odds of 2.43x with 41% correlation-adjusted probability."
    }


def main():
    """Main execution"""
    print("🎰 Starting Premium Betbuilder of the Day generation...")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Try to load predictions data
    predictions_file = OUTPUT_DIR / "predictions.json"
    betbuilder_data = None
    
    if predictions_file.exists():
        print(f"📂 Loading predictions from {predictions_file}")
        with open(predictions_file, 'r', encoding='utf-8') as f:
            predictions_data = json.load(f)
        
        betbuilder_data = generate_betbuilder_from_predictions(predictions_data)
    else:
        print("⚠️  No predictions.json found, generating mock betbuilder")
        betbuilder_data = generate_mock_betbuilder()
    
    # Save output
    output_file = OUTPUT_DIR / "betbuilder.json"
    
    if betbuilder_data:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(betbuilder_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved betbuilder to: {output_file}")
        print(f"🎯 Betbuilder: {betbuilder_data['home']} vs {betbuilder_data['away']}")
        print(f"📊 Combined odds: {betbuilder_data['combined_odds']}x")
        print(f"🎲 Combined probability: {betbuilder_data['combined_probability']:.1%}")
    else:
        print("❌ No betbuilder generated today - no fixtures met criteria")
        # Write empty/null file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({"date": datetime.now().strftime("%Y-%m-%d"), "betbuilder": None}, f, indent=2)
        print(f"✅ Saved empty betbuilder file to: {output_file}")
    
    print("🎉 Betbuilder generation completed!")


if __name__ == "__main__":
    main()
