#!/usr/bin/env python3
"""
Comprehensive Fixture Database Builder
Fetches ALL fixtures from ALL leagues worldwide (like FlashScore)
Creates persistent database with past results and upcoming fixtures
"""
import os
import json
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from collections import defaultdict

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY")
API_BASE_URL = "https://v3.football.api-sports.io"

# Paths
REPO_ROOT = Path(__file__).parent.parent.parent
FIXTURES_DB_DIR = REPO_ROOT / "shared" / "fixtures_database"
FIXTURES_DB_DIR.mkdir(parents=True, exist_ok=True)

print("="*80)
print("🌍 COMPREHENSIVE FIXTURE DATABASE BUILDER")
print("="*80)

def get_headers() -> Dict[str, str]:
    """Get API headers"""
    if not API_FOOTBALL_KEY:
        raise ValueError("❌ API_FOOTBALL_KEY environment variable not set!")
    
    return {
        "x-apisports-key": API_FOOTBALL_KEY
    }

def fetch_all_leagues() -> List[Dict]:
    """Fetch all available leagues from API-Football"""
    print("\n📋 Fetching all available leagues...")
    
    url = f"{API_BASE_URL}/leagues"
    
    try:
        response = requests.get(url, headers=get_headers(), timeout=15)
        response.raise_for_status()
        data = response.json()
        
        leagues = data.get("response", [])
        print(f"  ✅ Found {len(leagues)} leagues worldwide")
        return leagues
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return []

def fetch_fixtures_for_date(date: str) -> List[Dict]:
    """
    Fetch ALL fixtures for a specific date (all leagues)
    
    Args:
        date: Date in YYYY-MM-DD format
    
    Returns:
        List of all fixtures for that date
    """
    url = f"{API_BASE_URL}/fixtures"
    params = {
        "date": date
    }
    
    try:
        response = requests.get(url, headers=get_headers(), params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        fixtures = data.get("response", [])
        return fixtures
    
    except Exception as e:
        print(f"  ❌ Error fetching fixtures for {date}: {e}")
        return []

def fetch_fixtures_date_range(start_date: datetime, days: int = 7) -> Dict:
    """
    Fetch fixtures for a date range
    
    Args:
        start_date: Starting date
        days: Number of days to fetch (positive = future, negative = past)
    
    Returns:
        Dictionary with fixtures grouped by date
    """
    fixtures_by_date = {}
    
    for day_offset in range(days):
        date = start_date + timedelta(days=day_offset)
        date_str = date.strftime("%Y-%m-%d")
        
        print(f"\n📅 Fetching fixtures for {date_str}...")
        fixtures = fetch_fixtures_for_date(date_str)
        
        if fixtures:
            fixtures_by_date[date_str] = fixtures
            print(f"  ✅ Found {len(fixtures)} fixtures")
        else:
            print(f"  ⚠️  No fixtures found")
    
    return fixtures_by_date

def organize_fixtures_by_league(fixtures: List[Dict]) -> Dict:
    """
    Organize fixtures by country and league (FlashScore style)
    
    Returns:
        {
            "country_name": {
                "league_name": {
                    "league_id": int,
                    "country": str,
                    "logo": str,
                    "flag": str,
                    "fixtures": [...]
                }
            }
        }
    """
    organized = defaultdict(lambda: defaultdict(lambda: {
        "league_id": None,
        "country": None,
        "logo": None,
        "flag": None,
        "fixtures": []
    }))
    
    for fixture in fixtures:
        league = fixture["league"]
        country = league["country"]
        league_name = league["name"]
        
        # Initialize league info if not set
        if organized[country][league_name]["league_id"] is None:
            organized[country][league_name]["league_id"] = league["id"]
            organized[country][league_name]["country"] = country
            organized[country][league_name]["logo"] = league.get("logo")
            organized[country][league_name]["flag"] = league.get("flag")
        
        # Add fixture
        organized[country][league_name]["fixtures"].append({
            "fixture_id": fixture["fixture"]["id"],
            "date": fixture["fixture"]["date"],
            "timestamp": fixture["fixture"]["timestamp"],
            "status": {
                "short": fixture["fixture"]["status"]["short"],
                "long": fixture["fixture"]["status"]["long"],
                "elapsed": fixture["fixture"]["status"].get("elapsed")
            },
            "venue": {
                "name": fixture["fixture"]["venue"].get("name"),
                "city": fixture["fixture"]["venue"].get("city")
            },
            "home_team": {
                "id": fixture["teams"]["home"]["id"],
                "name": fixture["teams"]["home"]["name"],
                "logo": fixture["teams"]["home"]["logo"]
            },
            "away_team": {
                "id": fixture["teams"]["away"]["id"],
                "name": fixture["teams"]["away"]["name"],
                "logo": fixture["teams"]["away"]["logo"]
            },
            "goals": {
                "home": fixture["goals"]["home"],
                "away": fixture["goals"]["away"]
            },
            "score": {
                "halftime": fixture["score"].get("halftime"),
                "fulltime": fixture["score"].get("fulltime"),
                "extratime": fixture["score"].get("extratime"),
                "penalty": fixture["score"].get("penalty")
            }
        })
    
    # Convert defaultdict to regular dict and sort
    result = {}
    for country in sorted(organized.keys()):
        result[country] = {}
        for league_name in sorted(organized[country].keys()):
            league_data = organized[country][league_name]
            # Sort fixtures by timestamp
            league_data["fixtures"].sort(key=lambda x: x["timestamp"])
            result[country][league_name] = league_data
    
    return result

def build_fixture_database():
    """
    Build comprehensive fixture database
    - Past 3 days (results)
    - Today (live + upcoming)
    - Next 7 days (upcoming)
    """
    print("\n" + "="*80)
    print("BUILDING COMPREHENSIVE FIXTURE DATABASE")
    print("="*80)
    
    today = datetime.now()
    
    # Fetch past results (3 days)
    print("\n📊 Fetching past results (3 days)...")
    past_start = today - timedelta(days=3)
    past_fixtures = fetch_fixtures_date_range(past_start, days=3)
    
    # Fetch today's fixtures
    print("\n📅 Fetching today's fixtures...")
    today_fixtures = fetch_fixtures_date_range(today, days=1)
    
    # Fetch upcoming fixtures (7 days)
    print("\n🔮 Fetching upcoming fixtures (7 days)...")
    future_start = today + timedelta(days=1)
    future_fixtures = fetch_fixtures_date_range(future_start, days=7)
    
    # Combine all fixtures
    all_fixtures_by_date = {**past_fixtures, **today_fixtures, **future_fixtures}
    
    # Organize by league for each date
    organized_database = {}
    
    for date_str, fixtures in all_fixtures_by_date.items():
        print(f"\n🗂️  Organizing {len(fixtures)} fixtures for {date_str}...")
        organized = organize_fixtures_by_league(fixtures)
        organized_database[date_str] = organized
        
        # Count leagues and countries
        num_countries = len(organized)
        num_leagues = sum(len(leagues) for leagues in organized.values())
        print(f"  ✅ {num_countries} countries, {num_leagues} leagues")
    
    # Save to database
    print("\n" + "="*80)
    print("SAVING FIXTURE DATABASE")
    print("="*80)
    
    # Save full database
    db_path = FIXTURES_DB_DIR / "fixtures_database.json"
    with open(db_path, 'w', encoding='utf-8') as f:
        json.dump({
            "last_updated": datetime.now().isoformat(),
            "date_range": {
                "start": (today - timedelta(days=3)).strftime("%Y-%m-%d"),
                "end": (today + timedelta(days=7)).strftime("%Y-%m-%d")
            },
            "fixtures_by_date": organized_database
        }, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved full database: {db_path}")
    
    # Save today's fixtures separately (for quick access)
    today_str = today.strftime("%Y-%m-%d")
    if today_str in organized_database:
        today_path = FIXTURES_DB_DIR / "today_fixtures.json"
        with open(today_path, 'w', encoding='utf-8') as f:
            json.dump({
                "date": today_str,
                "last_updated": datetime.now().isoformat(),
                "fixtures": organized_database[today_str]
            }, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Saved today's fixtures: {today_path}")
    
    # Generate summary statistics
    total_fixtures = sum(
        sum(
            len(league_data["fixtures"])
            for league_data in leagues.values()
        )
        for leagues in organized_database.values()
    )
    
    total_countries = len(set(
        country
        for date_fixtures in organized_database.values()
        for country in date_fixtures.keys()
    ))
    
    total_leagues = sum(
        len(leagues)
        for leagues in organized_database.values()
    )
    
    # Save summary
    summary = {
        "last_updated": datetime.now().isoformat(),
        "total_fixtures": total_fixtures,
        "total_countries": total_countries,
        "total_leagues": total_leagues,
        "date_range": {
            "start": (today - timedelta(days=3)).strftime("%Y-%m-%d"),
            "end": (today + timedelta(days=7)).strftime("%Y-%m-%d")
        },
        "fixtures_by_date": {
            date: sum(len(league["fixtures"]) for league in leagues.values())
            for date, leagues in organized_database.items()
        }
    }
    
    summary_path = FIXTURES_DB_DIR / "database_summary.json"
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)
    
    print(f"✅ Saved summary: {summary_path}")
    
    # Final summary
    print("\n" + "="*80)
    print("🎉 FIXTURE DATABASE BUILD COMPLETE!")
    print("="*80)
    print(f"📊 Total Fixtures: {total_fixtures}")
    print(f"🌍 Countries: {total_countries}")
    print(f"🏆 Leagues: {total_leagues}")
    print(f"📅 Date Range: {summary['date_range']['start']} to {summary['date_range']['end']}")
    print("="*80)
    
    return organized_database

def main():
    """Main execution"""
    build_fixture_database()

if __name__ == "__main__":
    main()
