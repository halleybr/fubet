"""Golden Bets Prediction Pipeline"""
import json
import pickle
from pathlib import Path
from typing import List, Dict, Any
from .filter import GoldenBetsFilter
import sys
sys.path.append('..')
from smart_bets_ai.predict import SmartBetsPredictor

class GoldenBetsPredictor:
    """Generates Golden Bets from Smart Bets predictions"""
    
    def __init__(self):
        self.smart_bets_predictor = SmartBetsPredictor()
        self.filter = GoldenBetsFilter()
    
    def predict(self, matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generate Golden Bets predictions
        
        Args:
            matches: List of match data dictionaries
            
        Returns:
            List of Golden Bets predictions
        """
        # Get Smart Bets predictions first
        smart_bets = self.smart_bets_predictor.predict(matches)
        
        # Filter to get Golden Bets
        golden_bets = self.filter.filter_golden_bets(smart_bets)
        
        return golden_bets
    
    def get_config(self) -> Dict[str, Any]:
        """Get current Golden Bets configuration"""
        return self.filter.get_config()
    
    def update_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update Golden Bets filter configuration
        
        Args:
            config: New configuration parameters
            
        Returns:
            Updated configuration
        """
        return self.filter.update_config(config)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about Golden Bets filtering"""
        return {
            "config": self.get_config(),
            "smart_bets_predictor": {
                "models_loaded": len(self.smart_bets_predictor.models),
                "model_types": list(self.smart_bets_predictor.models.keys())
            }
        }
    
    def validate_match_data(self, match: Dict[str, Any]) -> bool:
        """
        Validate that match data has required fields
        
        Args:
            match: Match data dictionary
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['id', 'home_team', 'away_team', 'date']
        return all(field in match for field in required_fields)
