"""Taker flow feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict

from ..common.logging import get_logger


class FlowFeatureEngineer:
    """Engineer taker buy/sell flow features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def compute_flow_features(
        self, 
        buy_volume: pd.Series, 
        sell_volume: pd.Series,
        buy_ratio: pd.Series,
        windows: list
    ) -> Dict[str, pd.Series]:
        """Compute taker flow features."""
        features = {}
        
        # Basic flow metrics
        total_volume = buy_volume + sell_volume
        
        features["buy_volume"] = buy_volume
        features["sell_volume"] = sell_volume
        features["total_volume"] = total_volume
        features["buy_ratio"] = buy_ratio
        
        # Flow imbalance
        features["flow_imbalance"] = (
            (buy_volume - sell_volume) / (total_volume + 1e-8)
        )
        
        # Divergence features
        features["buy_ratio_change_1h"] = buy_ratio.diff(1)
        features["buy_ratio_change_4h"] = buy_ratio.diff(4)
        
        # Rolling statistics
        for w in windows:
            features[f"buy_ratio_mean_{w}h"] = buy_ratio.rolling(w).mean()
            features[f"buy_ratio_std_{w}h"] = buy_ratio.rolling(w).std()
            features[f"flow_imbalance_mean_{w}h"] = features["flow_imbalance"].rolling(w).mean()
            
        # Volume features
        features["volume_change_1h"] = total_volume.pct_change(1)
        features["volume_change_4h"] = total_volume.pct_change(4)
        
        return features
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all flow features."""
        required_cols = ["buy_volume", "sell_volume", "buy_ratio"]
        
        if df.empty or not all(col in df.columns for col in required_cols):
            return pd.DataFrame()
            
        features = pd.DataFrame(
            self.compute_flow_features(
                df["buy_volume"],
                df["sell_volume"],
                df["buy_ratio"],
                [4, 12, 24]
            ),
            index=df.index
        )
        
        self.logger.info(f"Engineered {len(features.columns)} flow features")
        
        return features
