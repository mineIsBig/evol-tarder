"""Market regime feature engineering for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict

from ..common.logging import get_logger


class RegimeFeatureEngineer:
    """Engineer market regime classification features."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def detect_trend(self, prices: pd.Series, window: int = 24) -> pd.Series:
        """Detect trend direction."""
        ma = prices.rolling(window).mean()
        trend = np.where(prices > ma, 1, np.where(prices < ma, -1, 0))
        return pd.Series(trend, index=prices.index)
    
    def detect_mean_reversion(self, prices: pd.Series, window: int = 24) -> pd.Series:
        """Detect mean reversion signals."""
        ma = prices.rolling(window).mean()
        std = prices.rolling(window).std()
        zscore = (prices - ma) / std
        
        # Mean reversion when price is far from mean
        mean_revert = np.where(
            zscore > 2, -1,  # Overbought - expect reversion down
            np.where(zscore < -2, 1, 0)  # Oversold - expect reversion up
        )
        return pd.Series(mean_revert, index=prices.index)
    
    def detect_crowding(
        self, 
        long_ratio: pd.Series, 
        funding_rate: pd.Series
    ) -> Dict[str, pd.Series]:
        """Detect crowding conditions."""
        features = {}
        
        # Crowded long: high long ratio + positive funding
        features["crowded_long"] = (
            (long_ratio > long_ratio.rolling(24).mean() + long_ratio.rolling(24).std()) &
            (funding_rate > funding_rate.rolling(24).mean())
        ).astype(int)
        
        # Crowded short: low long ratio + negative funding
        features["crowded_short"] = (
            (long_ratio < long_ratio.rolling(24).mean() - long_ratio.rolling(24).std()) &
            (funding_rate < funding_rate.rolling(24).mean())
        ).astype(int)
        
        return features
    
    def detect_panic_flush(
        self, 
        liquidations: pd.Series, 
        price_change: pd.Series
    ) -> pd.Series:
        """Detect panic flush conditions."""
        liq_threshold = liquidations.rolling(24).mean() + 2 * liquidations.rolling(24).std()
        
        panic = (
            (liquidations > liq_threshold) &
            (price_change.abs() > 0.02)  # 2% price move
        ).astype(int)
        
        return panic
    
    def detect_squeeze(
        self, 
        funding_rate: pd.Series, 
        price_change: pd.Series
    ) -> pd.Series:
        """Detect squeeze conditions."""
        # Squeeze: extreme funding + price move against funding
        extreme_funding = funding_rate.abs() > funding_rate.rolling(24).mean() + 2 * funding_rate.rolling(24).std()
        
        squeeze = (
            extreme_funding &
            (np.sign(funding_rate) != np.sign(price_change))
        ).astype(int)
        
        return squeeze
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all regime features."""
        if df.empty:
            return pd.DataFrame()
            
        features = pd.DataFrame(index=df.index)
        
        # Trend detection
        if "close" in df.columns:
            features["trend_up"] = (self.detect_trend(df["close"]) == 1).astype(int)
            features["trend_down"] = (self.detect_trend(df["close"]) == -1).astype(int)
            features["mean_revert"] = self.detect_mean_reversion(df["close"])
            
        # Crowding detection
        if "long_ratio" in df.columns and "funding_rate" in df.columns:
            crowding = self.detect_crowding(df["long_ratio"], df["funding_rate"])
            features = pd.concat([features, pd.DataFrame(crowding)], axis=1)
            
        # Panic flush detection
        if "total_liquidations" in df.columns and "close" in df.columns:
            price_change = df["close"].pct_change()
            features["panic_flush"] = self.detect_panic_flush(
                df["total_liquidations"], 
                price_change
            )
            
        # Squeeze detection
        if "funding_rate" in df.columns and "close" in df.columns:
            price_change = df["close"].pct_change()
            features["squeeze"] = self.detect_squeeze(
                df["funding_rate"], 
                price_change
            )
        
        self.logger.info(f"Engineered {len(features.columns)} regime features")
        
        return features
