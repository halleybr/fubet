"""
Feature engineering public interface for Smart Bets AI.

For now we only expose FeatureEngineer, which is what the
training pipeline imports:

    from smart_bets_ai.features import FeatureEngineer
"""

from .feature_engineer import FeatureEngineer

__all__ = ["FeatureEngineer"]

__version__ = "2.0.0"

