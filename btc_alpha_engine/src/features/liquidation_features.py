"""Liquidation feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict

from ..common.logging import get_logger


class LiquidationFeatureEngineer:
    """Engineer liquidation-based features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def compute_liquidation_features(
        self, 
        long_liq: pd.Series, 
        short_liq: pd.Series,
        long_value: pd.Series,
        short_value: pd.Series,
        windows: list
    ) -> Dict[str, pd.Series]:
        """Compute liquidation features."""
        features = {}
        
        # Basic liquidation metrics
        total_liq = long_liq + short_liq
        total_value = long_value + short_value
        
        features["long_liquidations"] = long_liq
        features["short_liquidations"] = short_liq
        features["total_liquidations"] = total_liq
        features["long_liquidation_value"] = long_value
        features["short_liquidation_value"] = short_value
        features["total_liquidation_value"] = total_value
        
        # Imbalance features
        features["liquidation_imbalance"] = (
            (long_liq - short_liq) / (long_liq + short_liq + 1e-8)
        )
        
        features["liquidation_value_imbalance"] = (
            (long_value - short_value) / (long_value + short_value + 1e-8)
        )
        
        # Shock/cascade features
        for w in windows:
            features[f"liquidation_shock_{w}h"] = (
                total_liq.rolling(w).sum() / total_liq.rolling(w*2).sum()
            )
            
            features[f"liquidation_value_shock_{w}h"] = (
                total_value.rolling(w).sum() / total_value.rolling(w*2).sum()
            )
            
        # Rate features
        features["liquidation_rate"] = total_liq.rolling(1).mean()
        features["liquidation_value_rate"] = total_value.rolling(1).mean()
        
        return features
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all liquidation features."""
        required_cols = ["long_liquidations", "short_liquidations", "long_liquidation_value", "short_liquidation_value"]
        
        if df.empty or not all(col in df.columns for col in required_cols):
            return pd.DataFrame()
            
        features = pd.DataFrame(
            self.compute_liquidation_features(
                df["long_liquidations"],
                df["short_liquidations"],
                df["long_liquidation_value"],
                df["short_liquidation_value"],
                [1, 4, 12]
            ),
            index=df.index
        )
        
        self.logger.info(f"Engineered {len(features.columns)} liquidation features")
        
        return features
