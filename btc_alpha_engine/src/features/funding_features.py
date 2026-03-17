"""Funding rate feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict

from ..common.logging import get_logger


class FundingFeatureEngineer:
    """Engineer funding rate-based features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def compute_funding_stats(self, funding_rates: pd.Series, windows: list) -> Dict[str, pd.Series]:
        """Compute funding rate statistics."""
        features = {}
        
        # Level features
        features["funding_current"] = funding_rates
        features["funding_abs"] = funding_rates.abs()
        
        # Z-score features
        features["funding_zscore"] = (
            funding_rates - funding_rates.rolling(24).mean()
        ) / funding_rates.rolling(24).std()
        
        # Change features
        features["funding_change_1h"] = funding_rates.diff(1)
        features["funding_change_4h"] = funding_rates.diff(4)
        
        # Persistence features
        for w in windows:
            features[f"funding_mean_{w}h"] = funding_rates.rolling(w).mean()
            features[f"funding_std_{w}h"] = funding_rates.rolling(w).std()
            features[f"funding_min_{w}h"] = funding_rates.rolling(w).min()
            features[f"funding_max_{w}h"] = funding_rates.rolling(w).max()
            
        # Extreme value flags
        features["funding_extreme_positive"] = (
            funding_rates > funding_rates.rolling(24).mean() + 2 * funding_rates.rolling(24).std()
        ).astype(int)
        
        features["funding_extreme_negative"] = (
            funding_rates < funding_rates.rolling(24).mean() - 2 * funding_rates.rolling(24).std()
        ).astype(int)
        
        return features
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all funding features."""
        if df.empty or "funding_rate" not in df.columns:
            return pd.DataFrame()
            
        funding_rates = df["funding_rate"]
        features = pd.DataFrame(self.compute_funding_stats(funding_rates, [4, 12, 24]), index=df.index)
        
        self.logger.info(f"Engineered {len(features.columns)} funding features")
        
        return features
