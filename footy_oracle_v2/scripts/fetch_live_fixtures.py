#!/usr/bin/env python3
"""
Fetch live fixtures from API-Football
Replaces mock data with real upcoming matches
"""
import os
import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "630aac264ef27676e498d4f4edc212e0")
API_BASE_URL = "https://v3.football.api-sports.io"

# Top tier league IDs in API-Football
LEAGUE_IDS = {
    39: "Premier_League",      # England - Premier League
    140: "La_Liga",            # Spain - La Liga
    135: "Serie_A",            # Italy - Serie A
    78: "Bundesliga",          # Germany - Bundesliga
    61: "Ligue_1",             # France - Ligue 1
    2: "Champions_League",     # UEFA Champions League
    3: "Europa_League",        # UEFA Europa League
    144: "Championship"        # England - Championship
}

def get_headers() -> Dict[str, str]:
    """Get API headers with authentication"""
    return {
        "x-rapidapi-key": API_FOOTBALL_KEY,
        "x-rapidapi-host": "v3.football.api-sports.io"
    }

def fetch_fixtures_for_date(date: str, league_id: int) -> List[Dict]:
    """
    Fetch fixtures for a specific date and league
    
    Args:
        date: Date in YYYY-MM-DD format
        league_id: API-Football league ID
    
    Returns:
        List of fixture dictionaries
    """
    url = f"{API_BASE_URL}/fixtures"
    params = {
        "league": league_id,
        "date": date,
        "season": datetime.now().year
    }
    
    try:
        response = requests.get(url, headers=get_headers(), params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("response"):
            return data["response"]
        return []
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Error fetching fixtures for league {league_id}: {e}")
        return []

def fetch_all_fixtures_today() -> List[Dict]:
    """Fetch all fixtures for today across all top leagues"""
    today = datetime.now().strftime("%Y-%m-%d")
    all_fixtures = []
    
    print(f"🔍 Fetching fixtures for {today}...")
    
    for league_id, league_name in LEAGUE_IDS.items():
        print(f"  📡 Fetching {league_name}...")
        fixtures = fetch_fixtures_for_date(today, league_id)
        
        for fixture in fixtures:
            all_fixtures.append({
                "api_fixture": fixture,
                "league_name": league_name
            })
        
        print(f"    ✅ Found {len(fixtures)} fixtures")
    
    return all_fixtures

def fetch_all_fixtures_tomorrow() -> List[Dict]:
    """Fetch all fixtures for tomorrow across all top leagues"""
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    all_fixtures = []
    
    print(f"🔍 Fetching fixtures for {tomorrow}...")
    
    for league_id, league_name in LEAGUE_IDS.items():
        print(f"  📡 Fetching {league_name}...")
        fixtures = fetch_fixtures_for_date(tomorrow, league_id)
        
        for fixture in fixtures:
            all_fixtures.append({
                "api_fixture": fixture,
                "league_name": league_name
            })
        
        print(f"    ✅ Found {len(fixtures)} fixtures")
    
    return all_fixtures

def fetch_upcoming_fixtures(days: int = 2) -> List[Dict]:
    """
    Fetch upcoming fixtures for the next N days
    
    Args:
        days: Number of days to look ahead (default: 2)
    
    Returns:
        List of all fixtures
    """
    all_fixtures = []
    
    for day_offset in range(days):
        date = (datetime.now() + timedelta(days=day_offset)).strftime("%Y-%m-%d")
        print(f"\n🔍 Fetching fixtures for {date}...")
        
        for league_id, league_name in LEAGUE_IDS.items():
            fixtures = fetch_fixtures_for_date(date, league_id)
            
            for fixture in fixtures:
                all_fixtures.append({
                    "api_fixture": fixture,
                    "league_name": league_name,
                    "fetch_date": date
                })
            
            if fixtures:
                print(f"  ✅ {league_name}: {len(fixtures)} fixtures")
    
    return all_fixtures

def convert_to_prediction_format(api_fixtures: List[Dict]) -> List[Dict]:
    """
    Convert API-Football fixtures to our prediction format
    
    Args:
        api_fixtures: Raw fixtures from API-Football
    
    Returns:
        List of fixtures in our format
    """
    converted = []
    
    for item in api_fixtures:
        fixture = item["api_fixture"]
        league_name = item["league_name"]
        
        # Extract fixture data
        fixture_id = fixture["fixture"]["id"]
        home_team = fixture["teams"]["home"]["name"]
        away_team = fixture["teams"]["away"]["name"]
        kickoff = fixture["fixture"]["date"]  # ISO format
        
        converted.append({
            "fixture_id": fixture_id,
            "home_team": home_team,
            "away_team": away_team,
            "kickoff": kickoff,
            "league": league_name,
            "venue": fixture["fixture"]["venue"]["name"],
            "status": fixture["fixture"]["status"]["short"],
            "raw_api_data": fixture  # Keep for reference
        })
    
    return converted

def get_live_fixtures(days_ahead: int = 2) -> Dict:
    """
    Main function to get live fixtures
    
    Args:
        days_ahead: Number of days to look ahead
    
    Returns:
        Dictionary with fixtures and metadata
    """
    print("🚀 Fetching live fixtures from API-Football...")
    print(f"🔑 Using API Key: {API_FOOTBALL_KEY[:10]}...")
    
    # Fetch fixtures
    raw_fixtures = fetch_upcoming_fixtures(days=days_ahead)
    
    # Convert to our format
    fixtures = convert_to_prediction_format(raw_fixtures)
    
    print(f"\n✅ Total fixtures found: {len(fixtures)}")
    
    # Group by league
    by_league = {}
    for fixture in fixtures:
        league = fixture["league"]
        if league not in by_league:
            by_league[league] = []
        by_league[league].append(fixture)
    
    print("\n📊 Fixtures by league:")
    for league, league_fixtures in by_league.items():
        print(f"  {league}: {len(league_fixtures)} fixtures")
    
    return {
        "fetched_at": datetime.now().isoformat(),
        "total_fixtures": len(fixtures),
        "fixtures": fixtures,
        "by_league": by_league
    }

def main():
    """Test the fixture fetcher"""
    result = get_live_fixtures(days_ahead=2)
    
    # Save to file for inspection
    output_file = "live_fixtures_test.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Saved to {output_file}")
    
    # Print sample
    if result["fixtures"]:
        print("\n📋 Sample fixture:")
        sample = result["fixtures"][0]
        print(f"  {sample['home_team']} vs {sample['away_team']}")
        print(f"  League: {sample['league']}")
        print(f"  Kickoff: {sample['kickoff']}")
        print(f"  Fixture ID: {sample['fixture_id']}")

if __name__ == "__main__":
    main()
