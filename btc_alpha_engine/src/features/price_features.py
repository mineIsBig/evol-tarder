"""Price feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime

from ..common.logging import get_logger


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def compute_returns(self, prices: pd.Series, horizons: List[int]) -> Dict[str, pd.Series]:
        """Compute returns for multiple horizons."""
        features = {}
        for h in horizons:
            feature_name = f"return_{h}h"
            features[feature_name] = prices.pct_change(h).shift(-h)
        return features
    
    def compute_volatility(self, prices: pd.Series, windows: List[int]) -> Dict[str, pd.Series]:
        """Compute volatility features."""
        features = {}
        log_returns = np.log(prices / prices.shift(1))
        
        for w in windows:
            feature_name = f"volatility_{w}h"
            features[feature_name] = log_returns.rolling(window=w).std() * np.sqrt(24 * 365)
        
        return features
    
    def compute_moving_averages(self, prices: pd.Series, windows: List[int]) -> Dict[str, pd.Series]:
        """Compute moving average features."""
        features = {}
        
        for w in windows:
            ma = prices.rolling(window=w).mean()
            features[f"ma_{w}"] = ma
            features[f"price_ma_ratio_{w}"] = prices / ma
            
        return features
    
    def compute_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """Compute RSI indicator."""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def compute_bbands(self, prices: pd.Series, window: int = 20, num_std: float = 2.0) -> Dict[str, pd.Series]:
        """Compute Bollinger Bands features."""
        ma = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        
        upper = ma + (std * num_std)
        lower = ma - (std * num_std)
        
        return {
            "bb_upper": upper,
            "bb_lower": lower,
            "bb_width": (upper - lower) / ma,
            "bb_position": (prices - lower) / (upper - lower)
        }
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all price features."""
        if df.empty:
            return df
            
        features = pd.DataFrame(index=df.index)
        close_prices = df["close"]
        
        # Returns
        return_features = self.compute_returns(close_prices, [1, 4, 8, 12, 24])
        features = pd.concat([features, pd.DataFrame(return_features)], axis=1)
        
        # Volatility
        vol_features = self.compute_volatility(close_prices, [1, 4, 12, 24, 48, 72])
        features = pd.concat([features, pd.DataFrame(vol_features)], axis=1)
        
        # Moving averages
        ma_features = self.compute_moving_averages(close_prices, [12, 24, 48, 72, 168])
        features = pd.concat([features, pd.DataFrame(ma_features)], axis=1)
        
        # RSI
        features["rsi_14"] = self.compute_rsi(close_prices, 14)
        
        # Bollinger Bands
        bb_features = self.compute_bbands(close_prices)
        features = pd.concat([features, pd.DataFrame(bb_features)], axis=1)
        
        self.logger.info(f"Engineered {len(features.columns)} price features")
        
        return features
