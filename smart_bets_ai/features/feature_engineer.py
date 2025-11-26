import pandas as pd

class FeatureEngineer:
    def __init__(self):
        pass

    def prepare_training_data(self, df: pd.DataFrame, market: str):
        """
        Build features + target for the given market.
        Only 'goals' and 'btts' are supported now.
        """
        # Map our real columns to the markets
        target_map = {
            "goals": "label_over25",
            "btts": "label_btts",
            "cards": None,
            "corners": None,
        }

        target_col = target_map.get(market)

        # Unsupported market
        if target_col is None:
            raise ValueError(f"No target available for market: {market}")

        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' not found in DataFrame")

        # Minimal features
        features = df[
            [
                "home_goals",
                "away_goals",
            ]
        ]

        target = df[target_col]

        return features, target

