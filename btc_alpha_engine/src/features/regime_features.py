"""Market regime feature engineering for BTC Alpha Engine."""
from typing import List, Optional, Dict, Any

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class RegimeFeatureEngineer:
    """Engineer market regime detection features."""
    
    def __init__(self):
        self.trend_windows = [12, 24, 48, 72]  # hours
        self.vol_windows = [24, 48, 72]  # hours
    
    def detect_trend_regime(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Detect trend-based regimes.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with trend regime features added
        """
        df = df.copy()
        
        for window in self.trend_windows:
            # Simple moving average
            sma = df[price_col].rolling(window=window).mean()
            
            # Price vs SMA
            price_vs_sma = df[price_col] / sma
            
            # Trend strength (slope)
            trend_slope = (df[price_col] - df[price_col].shift(window)) / window
            
            # Trend regime flags
            df[f"trend_up_{window}h"] = (price_vs_sma > 1.02).astype(int)
            df[f"trend_down_{window}h"] = (price_vs_sma < 0.98).astype(int)
            df[f"trend_flat_{window}h"] = (
                (price_vs_sma >= 0.98) & (price_vs_sma <= 1.02)
            ).astype(int)
            
            # Trend strength
            df[f"trend_strength_{window}h"] = trend_slope / df[price_col].shift(window)
        
        # Overall trend regime
        df["regime_trend_up"] = (
            df[[f"trend_up_{w}h" for w in self.trend_windows]].sum(axis=1) >= 2
        ).astype(int)
        
        df["regime_trend_down"] = (
            df[[f"trend_down_{w}h" for w in self.trend_windows]].sum(axis=1) >= 2
        ).astype(int)
        
        return df
    
    def detect_volatility_regime(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Detect volatility-based regimes.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with volatility regime features added
        """
        df = df.copy()
        
        # Compute returns
        returns = df[price_col].pct_change()
        
        for window in self.vol_windows:
            # Realized volatility
            vol = returns.rolling(window=window).std() * np.sqrt(365 * 24)
            
            # Volatility percentiles
            vol_pctile = vol.rolling(window=window * 2).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
            
            # Volatility regime flags
            df[f"vol_high_{window}h"] = (vol_pctile > 0.8).astype(int)
            df[f"vol_low_{window}h"] = (vol_pctile < 0.2).astype(int)
            df[f"vol_normal_{window}h"] = (
                (vol_pctile >= 0.2) & (vol_pctile <= 0.8)
            ).astype(int)
            
            # Volatility level
            df[f"vol_level_{window}h"] = vol
        
        # Overall volatility regime
        df["regime_high_vol"] = (
            df[[f"vol_high_{w}h" for w in self.vol_windows]].sum(axis=1) >= 2
        ).astype(int)
        
        df["regime_low_vol"] = (
            df[[f"vol_low_{w}h" for w in self.vol_windows]].sum(axis=1) >= 2
        ).astype(int)
        
        return df
    
    def detect_crowding_regime(
        self,
        df: pd.DataFrame,
        long_short_col: str = "long_short_ratio"
    ) -> pd.DataFrame:
        """Detect crowding-based regimes.
        
        Args:
            df: DataFrame with long/short data
            long_short_col: Column name for long/short ratio
            
        Returns:
            DataFrame with crowding regime features added
        """
        df = df.copy()
        
        if long_short_col not in df.columns:
            logger.warning(f"{long_short_col} not found, skipping crowding regime")
            return df
        
        # Long/short ratio percentiles
        for window in [24, 48, 72]:
            ls_pctile = df[long_short_col].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
            
            # Crowding flags
            df[f"crowded_long_{window}h"] = (ls_pctile > 0.8).astype(int)
            df[f"crowded_short_{window}h"] = (ls_pctile < 0.2).astype(int)
        
        # Overall crowding regime
        df["regime_crowded_long"] = (
            df[[f"crowded_long_{w}h" for w in [24, 48, 72]]].sum(axis=1) >= 2
        ).astype(int)
        
        df["regime_crowded_short"] = (
            df[[f"crowded_short_{w}h" for w in [24, 48, 72]]].sum(axis=1) >= 2
        ).astype(int)
        
        return df
    
    def detect_stress_regime(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        liq_col: Optional[str] = "total_liquidation_usd"
    ) -> pd.DataFrame:
        """Detect market stress regimes.
        
        Args:
            df: DataFrame with price and liquidation data
            price_col: Column name for price
            liq_col: Optional column name for liquidations
            
        Returns:
            DataFrame with stress regime features added
        """
        df = df.copy()
        
        # Price crash detection
        returns = df[price_col].pct_change()
        
        # Panic flush: large negative return
        df["regime_panic_flush"] = (returns < -0.05).astype(int)
        
        # Squeeze: large positive return after decline
        df["regime_squeeze"] = (
            (returns > 0.05) & (returns.shift(1) < -0.02)
        ).astype(int)
        
        # Mean reversion: price returns to mean after deviation
        sma_24 = df[price_col].rolling(window=24).mean()
        deviation = (df[price_col] - sma_24) / sma_24
        
        df["regime_mean_revert"] = (
            (deviation.abs() > 0.05) & (deviation.diff().abs() < 0.01)
        ).astype(int)
        
        # Liquidation cascade
        if liq_col and liq_col in df.columns:
            liq_threshold = df[liq_col].quantile(0.9)
            df["regime_liq_cascade"] = (df[liq_col] > liq_threshold).astype(int)
        
        return df
    
    def compute_regime_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute summary regime classification.
        
        Args:
            df: DataFrame with regime features
            
        Returns:
            DataFrame with regime summary added
        """
        df = df.copy()
        
        # Primary regime classification
        conditions = [
            df.get("regime_trend_up", 0) == 1,
            df.get("regime_trend_down", 0) == 1,
            df.get("regime_high_vol", 0) == 1,
            df.get("regime_crowded_long", 0) == 1,
            df.get("regime_crowded_short", 0) == 1,
            df.get("regime_panic_flush", 0) == 1,
            df.get("regime_squeeze", 0) == 1,
            df.get("regime_mean_revert", 0) == 1,
        ]
        
        choices = [
            "trend_up",
            "trend_down",
            "high_volatility",
            "crowded_long",
            "crowded_short",
            "panic_flush",
            "squeeze",
            "mean_reverting",
        ]
        
        df["regime_primary"] = np.select(conditions, choices, default="neutral")
        
        # Regime confidence (number of supporting indicators)
        regime_cols = [c for c in df.columns if c.startswith("regime_") and c != "regime_primary"]
        df["regime_confidence"] = df[regime_cols].sum(axis=1)
        
        return df
    
    def compute_all_features(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        long_short_col: Optional[str] = "long_short_ratio",
        liq_col: Optional[str] = "total_liquidation_usd"
    ) -> pd.DataFrame:
        """Compute all regime-based features.
        
        Args:
            df: DataFrame with market data
            price_col: Column name for price
            long_short_col: Optional column name for long/short ratio
            liq_col: Optional column name for liquidations
            
        Returns:
            DataFrame with all regime features added
        """
        df = df.copy()
        
        df = self.detect_trend_regime(df, price_col)
        df = self.detect_volatility_regime(df, price_col)
        
        if long_short_col and long_short_col in df.columns:
            df = self.detect_crowding_regime(df, long_short_col)
        
        df = self.detect_stress_regime(df, price_col, liq_col)
        df = self.compute_regime_summary(df)
        
        logger.info(f"Computed regime features: {len(df.columns)} total columns")
        
        return df


def compute_regime_features(
    df: pd.DataFrame,
    price_col: str = "close",
    long_short_col: Optional[str] = "long_short_ratio",
    liq_col: Optional[str] = "total_liquidation_usd"
) -> pd.DataFrame:
    """Convenience function to compute all regime features.
    
    Args:
        df: DataFrame with market data
        price_col: Column name for price
        long_short_col: Optional column name for long/short ratio
        liq_col: Optional column name for liquidations
        
    Returns:
        DataFrame with all regime features
    """
    engineer = RegimeFeatureEngineer()
    return engineer.compute_all_features(df, price_col, long_short_col, liq_col)
