"""Open interest feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict

from ..common.logging import get_logger


class OIFeatureEngineer:
    """Engineer open interest-based features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def compute_oi_features(self, oi: pd.Series, price: pd.Series, windows: list) -> Dict[str, pd.Series]:
        """Compute open interest features."""
        features = {}
        
        # Level features
        features["oi_current"] = oi
        features["oi_log"] = np.log(oi)
        
        # Change features
        features["oi_change_1h"] = oi.diff(1)
        features["oi_change_4h"] = oi.diff(4)
        features["oi_pct_change_1h"] = oi.pct_change(1)
        features["oi_pct_change_4h"] = oi.pct_change(4)
        
        # Acceleration features
        for w in windows:
            features[f"oi_mean_{w}h"] = oi.rolling(w).mean()
            features[f"oi_std_{w}h"] = oi.rolling(w).std()
            features[f"oi_acceleration_{w}h"] = oi.diff().rolling(w).mean()
            
        # Divergence vs price
        if not price.empty:
            features["oi_price_divergence"] = (
                oi.pct_change(24) - price.pct_change(24)
            )
            
        # Z-score features
        features["oi_zscore"] = (
            oi - oi.rolling(24).mean()
        ) / oi.rolling(24).std()
        
        return features
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all open interest features."""
        if df.empty or "open_interest" not in df.columns:
            return pd.DataFrame()
            
        oi = df["open_interest"]
        price = df.get("close", pd.Series())
        
        features = pd.DataFrame(
            self.compute_oi_features(oi, price, [4, 12, 24]), 
            index=df.index
        )
        
        self.logger.info(f"Engineered {len(features.columns)} open interest features")
        
        return features
