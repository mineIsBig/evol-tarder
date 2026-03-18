"""Market regime feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class RegimeFeatureEngineer:
    """Engineer market regime-based features."""
    
    def __init__(self):
        self.trend_window = 24
        self.volatility_window = 24
    
    def detect_trend_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect trend-based regimes."""
        df = df.copy()
        
        if "close" not in df.columns:
            logger.warning("No close price column found")
            return df
        
        # Calculate trend using moving averages
        df["sma_fast"] = df["close"].rolling(12).mean()
        df["sma_slow"] = df["close"].rolling(48).mean()
        
        # Trend direction
        df["trend_direction"] = np.where(
            df["sma_fast"] > df["sma_slow"], 1,
            np.where(df["sma_fast"] < df["sma_slow"], -1, 0)
        )
        
        # Trend strength (ADX-like)
        df["trend_strength"] = (df["sma_fast"] - df["sma_slow"]).abs() / df["close"]
        
        # Trend regime flags
        df["regime_trend_up"] = (df["trend_direction"] == 1).astype(int)
        df["regime_trend_down"] = (df["trend_direction"] == -1).astype(int)
        
        logger.info("Detected trend regimes")
        return df
    
    def detect_mean_reversion_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect mean reversion regimes."""
        df = df.copy()
        
        if "close" not in df.columns:
            return df
        
        # Bollinger Band position
        if "bb_position" not in df.columns:
            df["sma_20"] = df["close"].rolling(20).mean()
            df["std_20"] = df["close"].rolling(20).std()
            df["bb_upper"] = df["sma_20"] + 2 * df["std_20"]
            df["bb_lower"] = df["sma_20"] - 2 * df["std_20"]
            df["bb_position"] = (df["close"] - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"])
        
        # Mean reversion signals
        df["regime_mean_revert"] = (
            (df["bb_position"] > 0.8) | (df["bb_position"] < 0.2)
        ).astype(int)
        
        # Oversold/Overbought
        df["regime_oversold"] = (df["bb_position"] < 0.1).astype(int)
        df["regime_overbought"] = (df["bb_position"] > 0.9).astype(int)
        
        logger.info("Detected mean reversion regimes")
        return df
    
    def detect_crowding_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect crowding regimes from funding and OI data."""
        df = df.copy()
        
        # Crowded long: high funding + high OI
        if "funding_rate" in df.columns and "open_interest" in df.columns:
            funding_high = df["funding_rate"] > df["funding_rate"].quantile(0.8)
            oi_high = df["open_interest"] > df["open_interest"].quantile(0.8)
            
            df["regime_crowded_long"] = (funding_high & oi_high).astype(int)
        
        # Crowded short: very negative funding + high OI
        if "funding_rate" in df.columns and "open_interest" in df.columns:
            funding_low = df["funding_rate"] < df["funding_rate"].quantile(0.2)
            oi_high = df["open_interest"] > df["open_interest"].quantile(0.8)
            
            df["regime_crowded_short"] = (funding_low & oi_high).astype(int)
        
        logger.info("Detected crowding regimes")
        return df
    
    def detect_stress_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect market stress regimes."""
        df = df.copy()
        
        # Panic flush: high liquidations + sharp price drop
        if "total_liquidation_usd" in df.columns:
            liq_high = df["total_liquidation_usd"] > df["total_liquidation_usd"].quantile(0.95)
            
            if "return_1h" in df.columns:
                price_drop = df["return_1h"] < -0.02
                df["regime_panic_flush"] = (liq_high & price_drop).astype(int)
            
            # Squeeze: high liquidations + price rise (short squeeze)
            if "return_1h" in df.columns:
                price_rise = df["return_1h"] > 0.02
                df["regime_squeeze"] = (liq_high & price_rise).astype(int)
        
        # High volatility regime
        if "volatility_24h" in df.columns:
            df["regime_high_vol"] = (
                df["volatility_24h"] > df["volatility_24h"].quantile(0.9)
            ).astype(int)
        
        logger.info("Detected stress regimes")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all regime-based features."""
        df = df.copy()
        
        df = self.detect_trend_regime(df)
        df = self.detect_mean_reversion_regime(df)
        df = self.detect_crowding_regime(df)
        df = self.detect_stress_regime(df)
        
        logger.info("Engineered all regime features")
        return df