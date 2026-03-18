"""Market regime feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.common.logging import get_logger
from src.common.types import Regime

logger = get_logger(__name__)


class RegimeFeatureEngineer:
    """Engineer market regime-based features."""
    
    def __init__(self):
        self.windows = [12, 24, 48, 72]
    
    def detect_trend_regime(self, df: pd.DataFrame, 
                            price_col: str = "close") -> pd.DataFrame:
        """Detect trend-based regimes.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with trend regime features
        """
        df = df.copy()
        
        # Calculate returns
        returns = df[price_col].pct_change()
        
        # Trend detection using moving averages
        for window in self.windows:
            sma = df[price_col].rolling(window=window).mean()
            df[f"price_above_sma_{window}h"] = (df[price_col] > sma).astype(int)
            
            # Trend strength
            df[f"trend_strength_{window}h"] = (df[price_col] - sma) / sma
        
        # ADX-like trend strength
        for window in [14, 24]:
            plus_dm = df[price_col].diff().clip(lower=0)
            minus_dm = (-df[price_col].diff()).clip(lower=0)
            
            tr = df[price_col].diff().abs()
            atr = tr.rolling(window=window).mean()
            
            plus_di = 100 * plus_dm.rolling(window=window).mean() / atr
            minus_di = 100 * minus_dm.rolling(window=window).mean() / atr
            
            dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di + 1e-10)
            df[f"adx_{window}h"] = dx.rolling(window=window).mean()
        
        # Trend regime classification
        conditions = [
            (df["trend_strength_24h"] > 0.02),
            (df["trend_strength_24h"] < -0.02),
            (df["adx_14h"] > 25)
        ]
        choices = ["trend_up", "trend_down", "trending"]
        df["trend_regime"] = np.select(conditions, choices, default="ranging")
        
        return df
    
    def detect_mean_reversion_regime(self, df: pd.DataFrame,
                                      price_col: str = "close") -> pd.DataFrame:
        """Detect mean reversion regimes.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with mean reversion features
        """
        df = df.copy()
        
        # Bollinger Band position
        for window in [20, 50]:
            sma = df[price_col].rolling(window=window).mean()
            std = df[price_col].rolling(window=window).std()
            
            upper = sma + 2 * std
            lower = sma - 2 * std
            
            df[f"bb_position_{window}h"] = (df[price_col] - sma) / (2 * std + 1e-10)
            
            # Mean reversion signals
            df[f"bb_overbought_{window}h"] = (df[price_col] >= upper).astype(int)
            df[f"bb_oversold_{window}h"] = (df[price_col] <= lower).astype(int)
        
        # RSI mean reversion
        for window in [6, 14, 24]:
            delta = df[price_col].diff()
            gain = delta.where(delta > 0, 0).rolling(window=window).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
            rs = gain / (loss + 1e-10)
            rsi = 100 - (100 / (1 + rs))
            
            df[f"rsi_overbought_{window}h"] = (rsi > 70).astype(int)
            df[f"rsi_oversold_{window}h"] = (rsi < 30).astype(int)
        
        # Mean reversion regime
        conditions = [
            (df["bb_overbought_20h"] == 1) | (df["rsi_overbought_14h"] == 1),
            (df["bb_oversold_20h"] == 1) | (df["rsi_oversold_14h"] == 1)
        ]
        choices = ["overbought", "oversold"]
        df["mr_regime"] = np.select(conditions, choices, default="neutral")
        
        return df
    
    def detect_crowding_regime(self, df: pd.DataFrame,
                                long_short_col: str = "long_short_ratio") -> pd.DataFrame:
        """Detect crowding regimes based on long/short ratios.
        
        Args:
            df: DataFrame with long/short data
            long_short_col: Column name for long/short ratio
            
        Returns:
            DataFrame with crowding features
        """
        df = df.copy()
        
        if long_short_col not in df.columns:
            logger.warning(f"{long_short_col} not found, skipping crowding features")
            return df
        
        # Long/short ratio z-score
        for window in self.windows:
            mean = df[long_short_col].rolling(window=window).mean()
            std = df[long_short_col].rolling(window=window).std()
            df[f"ls_zscore_{window}h"] = (df[long_short_col] - mean) / (std + 1e-10)
        
        # Crowding detection
        df["crowded_long"] = (df[long_short_col] > 2.0).astype(int)
        df["crowded_short"] = (df[long_short_col] < 0.5).astype(int)
        
        # Crowding regime
        conditions = [
            df["crowded_long"] == 1,
            df["crowded_short"] == 1
        ]
        choices = ["crowded_long", "crowded_short"]
        df["crowding_regime"] = np.select(conditions, choices, default="balanced")
        
        return df
    
    def detect_liquidation_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect liquidation/panic regimes.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            DataFrame with liquidation regime features
        """
        df = df.copy()
        
        if "liq_total" not in df.columns:
            logger.warning("Liquidation data not found, skipping liquidation regime features")
            return df
        
        # Liquidation spike detection
        for window in [6, 12, 24]:
            p95 = df["liq_total"].rolling(window=window).quantile(0.95)
            df[f"liq_spike_{window}h"] = (df["liq_total"] > p95).astype(int)
        
        # Panic flush detection (large liquidations + price drop)
        if "return_1h" in df.columns:
            df["panic_flush"] = (
                (df["liq_spike_12h"] == 1) & (df["return_1h"] < -0.02)
            ).astype(int)
        
        # Squeeze detection (large liquidations + price rise)
        if "return_1h" in df.columns:
            df["squeeze"] = (
                (df["liq_spike_12h"] == 1) & (df["return_1h"] > 0.02)
            ).astype(int)
        
        # Liquidation regime
        conditions = [
            df.get("panic_flush", 0) == 1,
            df.get("squeeze", 0) == 1
        ]
        choices = ["panic_flush", "squeeze"]
        df["liq_regime"] = np.select(conditions, choices, default="normal")
        
        return df
    
    def calculate_regime_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all regime features.
        
        Args:
            df: DataFrame with market data
            
        Returns:
            DataFrame with all regime features
        """
        logger.info("Engineering regime features...")
        
        df = self.detect_trend_regime(df)
        df = self.detect_mean_reversion_regime(df)
        df = self.detect_crowding_regime(df)
        df = self.detect_liquidation_regime(df)
        
        # Combined regime classification
        df["regime_combined"] = df["trend_regime"] + "_" + df["mr_regime"]
        
        feature_count = len([c for c in df.columns if "regime" in c or "crowd" in c])
        logger.info(f"Engineered {feature_count} regime features")
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame,
                              price_col: str = "close") -> pd.DataFrame:
        """Calculate all regime features.
        
        Args:
            df: DataFrame with market data
            price_col: Column name for price
            
        Returns:
            DataFrame with all regime features
        """
        return self.calculate_regime_features(df)


def engineer_regime_features(df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
    """Convenience function to engineer all regime features.
    
    Args:
        df: DataFrame with market data
        price_col: Column name for price
        
    Returns:
        DataFrame with all regime features
    """
    engineer = RegimeFeatureEngineer()
    return engineer.engineer_all_features(df, price_col)