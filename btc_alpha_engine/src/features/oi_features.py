"""Open interest feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class OIFeatureEngineer:
    """Engineer open interest-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]
    
    def calculate_oi_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI level features."""
        df = df.copy()
        
        if "open_interest" not in df.columns:
            logger.warning("No open_interest column found")
            return df
        
        # OI moving averages
        for window in self.windows:
            df[f"oi_sma_{window}h"] = df["open_interest"].rolling(window).mean()
            df[f"oi_ratio_{window}h"] = df["open_interest"] / df[f"oi_sma_{window}h"]
        
        # OI percentile
        df["oi_percentile"] = df["open_interest"].rolling(168).apply(
            lambda x: pd.Series(x).rank(pct=True).iloc[-1]
        )
        
        logger.info("Calculated OI level features")
        return df
    
    def calculate_oi_change(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI change features."""
        df = df.copy()
        
        if "open_interest" not in df.columns:
            return df
        
        # OI changes at different horizons
        for h in [1, 4, 8, 24]:
            df[f"oi_change_{h}h"] = df["open_interest"].diff(h)
            df[f"oi_change_pct_{h}h"] = df["open_interest"].pct_change(h)
        
        # OI acceleration (change of change)
        df["oi_acceleration"] = df["oi_change_1h"].diff()
        
        logger.info("Calculated OI change features")
        return df
    
    def calculate_oi_divergence(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI-price divergence features."""
        df = df.copy()
        
        if "open_interest" not in df.columns or "close" not in df.columns:
            return df
        
        # Price change
        df["price_change_24h"] = df["close"].pct_change(24)
        
        # OI change
        df["oi_change_24h"] = df["open_interest"].pct_change(24)
        
        # Divergence: OI up, price down = potential bearish
        # Divergence: OI down, price up = potential bullish
        df["oi_price_divergence"] = df["oi_change_24h"] - df["price_change_24h"]
        
        # Divergence flags
        df["oi_rising_price_falling"] = (
            (df["oi_change_24h"] > 0) & (df["price_change_24h"] < 0)
        ).astype(int)
        
        df["oi_falling_price_rising"] = (
            (df["oi_change_24h"] < 0) & (df["price_change_24h"] > 0)
        ).astype(int)
        
        logger.info("Calculated OI divergence features")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all OI-based features."""
        df = df.copy()
        
        df = self.calculate_oi_level(df)
        df = self.calculate_oi_change(df)
        df = self.calculate_oi_divergence(df)
        
        logger.info("Engineered all OI features")
        return df