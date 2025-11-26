#!/usr/bin/env python3
"""
Cloud-compatible ML model training script
Trains models using API-Football historical data
"""
import os
import sys
import json
import joblib
import requests
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

# Cloud-compatible paths
REPO_ROOT = Path(__file__).parent.parent.parent
MODELS_DIR = REPO_ROOT / "footy_oracle_v2" / "models"
OUTPUT_DIR = REPO_ROOT / "shared" / "ml_outputs"

# API Configuration
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "630aac264ef27676e498d4f4edc212e0")
API_BASE_URL = "https://v3.football.api-sports.io"

# Top leagues for training data
LEAGUE_IDS = {
    39: "Premier_League",
    140: "La_Liga",
    135: "Serie_A",
    78: "Bundesliga",
    61: "Ligue_1"
}

print("="*80)
print("🤖 CLOUD ML TRAINING PIPELINE")
print("="*80)

def get_headers():
    """Get API headers"""
    return {
        "x-rapidapi-key": API_FOOTBALL_KEY,
        "x-rapidapi-host": "v3.football.api-sports.io"
    }

def fetch_historical_fixtures(league_id: int, season: int, limit: int = 50) -> list:
    """Fetch historical fixtures with statistics"""
    print(f"\n📡 Fetching historical data for league {league_id}, season {season}...")
    
    url = f"{API_BASE_URL}/fixtures"
    params = {
        "league": league_id,
        "season": season,
        "status": "FT"  # Only finished matches
    }
    
    try:
        response = requests.get(url, headers=get_headers(), params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        fixtures = data.get("response", [])[:limit]
        print(f"  ✅ Fetched {len(fixtures)} fixtures")
        return fixtures
    
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return []

def extract_features_from_fixture(fixture: dict) -> dict:
    """Extract training features from a fixture"""
    try:
        # Basic match info
        home_goals = fixture["goals"]["home"] or 0
        away_goals = fixture["goals"]["away"] or 0
        
        # Get statistics if available
        stats = fixture.get("statistics", [])
        home_stats = {}
        away_stats = {}
        
        if len(stats) >= 2:
            for stat in stats[0].get("statistics", []):
                home_stats[stat["type"]] = stat["value"]
            for stat in stats[1].get("statistics", []):
                away_stats[stat["type"]] = stat["value"]
        
        # Extract numeric values
        def safe_int(val):
            if val is None:
                return 0
            if isinstance(val, str):
                val = val.replace("%", "")
            try:
                return int(val)
            except:
                return 0
        
        # Create feature dict
        features = {
            # Goals
            "goals_home": home_goals,
            "goals_away": away_goals,
            
            # Shots
            "shots_home": safe_int(home_stats.get("Shots on Goal", 0)),
            "shots_away": safe_int(away_stats.get("Shots on Goal", 0)),
            
            # Corners
            "corners_home": safe_int(home_stats.get("Corner Kicks", 0)),
            "corners_away": safe_int(away_stats.get("Corner Kicks", 0)),
            
            # Cards
            "yellow_cards_home": safe_int(home_stats.get("Yellow Cards", 0)),
            "yellow_cards_away": safe_int(away_stats.get("Yellow Cards", 0)),
            "red_cards_home": safe_int(home_stats.get("Red Cards", 0)),
            "red_cards_away": safe_int(away_stats.get("Red Cards", 0)),
            
            # Possession
            "possession_home": safe_int(home_stats.get("Ball Possession", 50)),
            "possession_away": safe_int(away_stats.get("Ball Possession", 50)),
        }
        
        # Calculate labels
        features["label_over25"] = int((home_goals + away_goals) > 2.5)
        features["label_btts"] = int((home_goals > 0) and (away_goals > 0))
        features["label_corners_over95"] = int((features["corners_home"] + features["corners_away"]) > 9.5)
        features["label_cards_over35"] = int((
            features["yellow_cards_home"] + features["yellow_cards_away"] +
            features["red_cards_home"] + features["red_cards_away"]
        ) > 3.5)
        
        return features
    
    except Exception as e:
        print(f"    ⚠️ Error extracting features: {e}")
        return None

def fetch_training_data(num_matches: int = 200) -> pd.DataFrame:
    """Fetch and prepare training data from API-Football"""
    print("\n" + "="*80)
    print("STEP 1: FETCHING TRAINING DATA FROM API-FOOTBALL")
    print("="*80)
    
    all_features = []
    current_season = datetime.now().year
    
    # Fetch from multiple leagues and seasons
    for league_id, league_name in LEAGUE_IDS.items():
        print(f"\n📊 League: {league_name}")
        
        # Try current and previous season
        for season in [current_season, current_season - 1]:
            fixtures = fetch_historical_fixtures(league_id, season, limit=40)
            
            for fixture in fixtures:
                features = extract_features_from_fixture(fixture)
                if features:
                    all_features.append(features)
            
            if len(all_features) >= num_matches:
                break
        
        if len(all_features) >= num_matches:
            break
    
    print(f"\n✅ Collected {len(all_features)} training samples")
    
    if len(all_features) < 50:
        print("⚠️ Warning: Limited training data. Using synthetic augmentation...")
        # Add synthetic variations
        synthetic = []
        for feat in all_features[:20]:
            for _ in range(3):
                synth = feat.copy()
                # Add small random variations
                for key in ["shots_home", "shots_away", "corners_home", "corners_away"]:
                    if key in synth:
                        synth[key] = max(0, synth[key] + np.random.randint(-2, 3))
                synthetic.append(synth)
        all_features.extend(synthetic)
        print(f"  ✅ Augmented to {len(all_features)} samples")
    
    return pd.DataFrame(all_features)

def train_model(X_train, X_test, y_train, y_test, model_name: str) -> dict:
    """Train a single XGBoost model"""
    print(f"\n🤖 Training {model_name}...")
    
    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="binary:logistic",
        eval_metric="logloss",
        tree_method="hist",
        n_jobs=-1,
        random_state=42
    )
    
    model.fit(X_train, y_train, verbose=False)
    
    # Predictions
    y_proba = model.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= 0.5).astype(int)
    
    # Metrics
    acc = accuracy_score(y_test, y_pred)
    try:
        auc = roc_auc_score(y_test, y_proba)
    except:
        auc = 0.5
    
    try:
        logloss = log_loss(y_test, y_proba)
    except:
        logloss = 0.69
    
    print(f"  ✅ Accuracy: {acc:.3f} | AUC: {auc:.3f} | LogLoss: {logloss:.3f}")
    
    return {
        "model": model,
        "accuracy": acc,
        "auc": auc,
        "log_loss": logloss
    }

def main():
    """Main training pipeline"""
    
    # Step 1: Fetch training data
    df = fetch_training_data(num_matches=200)
    
    if len(df) < 30:
        print("\n❌ Insufficient training data!")
        sys.exit(1)
    
    # Step 2: Prepare features
    print("\n" + "="*80)
    print("STEP 2: PREPARING FEATURES")
    print("="*80)
    
    feature_cols = [
        "shots_home", "shots_away",
        "corners_home", "corners_away",
        "yellow_cards_home", "yellow_cards_away",
        "red_cards_home", "red_cards_away",
        "possession_home", "possession_away"
    ]
    
    # Ensure all features exist
    for col in feature_cols:
        if col not in df.columns:
            df[col] = 0
    
    X = df[feature_cols].fillna(0).values
    print(f"✅ Feature matrix: {X.shape}")
    
    # Step 3: Train models
    print("\n" + "="*80)
    print("STEP 3: TRAINING MODELS")
    print("="*80)
    
    models_config = [
        ("over25", "label_over25"),
        ("btts", "label_btts"),
        ("corners_over95", "label_corners_over95"),
        ("cards_over35", "label_cards_over35")
    ]
    
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    trained_models = {}
    metrics = {}
    
    for model_name, label_col in models_config:
        if label_col not in df.columns:
            print(f"⚠️ Skipping {model_name}: label not found")
            continue
        
        y = df[label_col].fillna(0).astype(int)
        
        if y.nunique() < 2:
            print(f"⚠️ Skipping {model_name}: insufficient label variance")
            continue
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Train
        result = train_model(X_train, X_test, y_train, y_test, model_name)
        
        # Save model
        model_path = MODELS_DIR / f"{model_name}.pkl"
        joblib.dump(result["model"], model_path)
        print(f"  💾 Saved: {model_path}")
        
        trained_models[model_name] = result["model"]
        metrics[model_name] = {
            "accuracy": result["accuracy"],
            "auc": result["auc"],
            "log_loss": result["log_loss"]
        }
    
    # Step 4: Save metadata
    print("\n" + "="*80)
    print("STEP 4: SAVING METADATA")
    print("="*80)
    
    metadata = {
        "trained_at": datetime.now().isoformat(),
        "version": "v27_cloud",
        "training_samples": len(df),
        "features": feature_cols,
        "models": list(trained_models.keys()),
        "metrics": metrics
    }
    
    metadata_path = MODELS_DIR / "metadata.json"
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"✅ Saved metadata: {metadata_path}")
    
    # Final summary
    print("\n" + "="*80)
    print("🎉 TRAINING COMPLETE!")
    print("="*80)
    print(f"📊 Trained {len(trained_models)} models")
    print(f"📈 Training samples: {len(df)}")
    print(f"📁 Models saved to: {MODELS_DIR}")
    print("="*80)
    
    # Print metrics table
    print("\n📊 Model Performance:")
    print("-" * 60)
    print(f"{'Model':<20} {'Accuracy':<12} {'AUC':<12} {'LogLoss':<12}")
    print("-" * 60)
    for name, m in metrics.items():
        print(f"{name:<20} {m['accuracy']:<12.3f} {m['auc']:<12.3f} {m['log_loss']:<12.3f}")
    print("-" * 60)

if __name__ == "__main__":
    main()
