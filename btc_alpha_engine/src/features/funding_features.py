"""Funding rate feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FundingFeatureEngineer:
    """Engineer funding rate-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]
    
    def calculate_funding_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate level features."""
        df = df.copy()
        
        # Current funding rate
        df["funding_rate"] = df["funding_rate"].fillna(0)
        
        # Funding rate sign (positive = longs pay shorts)
        df["funding_sign"] = np.sign(df["funding_rate"])
        
        # Funding rate magnitude
        df["funding_abs"] = df["funding_rate"].abs()
        
        # Extreme funding flags
        df["funding_extreme_high"] = (df["funding_rate"] > df["funding_rate"].quantile(0.95)).astype(int)
        df["funding_extreme_low"] = (df["funding_rate"] < df["funding_rate"].quantile(0.05)).astype(int)
        
        logger.info("Calculated funding level features")
        return df
    
    def calculate_funding_change(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate change features."""
        df = df.copy()
        
        # Changes at different horizons
        for h in [1, 4, 8, 24]:
            df[f"funding_change_{h}h"] = df["funding_rate"].diff(h)
        
        # Rate of change
        df["funding_roc"] = df["funding_rate"].pct_change()
        
        logger.info("Calculated funding change features")
        return df
    
    def calculate_funding_zscore(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate z-scores."""
        df = df.copy()
        
        for window in self.windows:
            rolling_mean = df["funding_rate"].rolling(window).mean()
            rolling_std = df["funding_rate"].rolling(window).std()
            df[f"funding_zscore_{window}h"] = (df["funding_rate"] - rolling_mean) / rolling_std.replace(0, np.nan)
        
        logger.info("Calculated funding z-score features")
        return df
    
    def calculate_funding_persistence(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate persistence features."""
        df = df.copy()
        
        # Consecutive periods of same sign
        df["funding_sign_change"] = (df["funding_sign"].diff() != 0).astype(int)
        
        # Count consecutive periods
        df["funding_consecutive"] = df["funding_sign_change"].cumsum()
        df["funding_consecutive"] = df.groupby("funding_consecutive")["funding_consecutive"].cumcount() + 1
        
        # Reset on sign change
        df.loc[df["funding_sign_change"] == 1, "funding_consecutive"] = 0
        
        logger.info("Calculated funding persistence features")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all funding-based features."""
        df = df.copy()
        
        if "funding_rate" not in df.columns:
            logger.warning("No funding_rate column found, skipping funding features")
            return df
        
        df = self.calculate_funding_level(df)
        df = self.calculate_funding_change(df)
        df = self.calculate_funding_zscore(df)
        df = self.calculate_funding_persistence(df)
        
        logger.info("Engineered all funding features")
        return df