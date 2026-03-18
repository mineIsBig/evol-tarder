"""Price-based feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    def __init__(self):
        self.horizons = [1, 4, 8, 12, 24]
        self.vol_windows = [6, 12, 24, 48, 72]
    
    def calculate_returns(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate returns for multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with return features added
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"return_{h}h"] = df[price_col].pct_change(h)
        
        return df
    
    def calculate_log_returns(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate log returns for multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with log return features added
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"log_return_{h}h"] = np.log(df[price_col] / df[price_col].shift(h))
        
        return df
    
    def calculate_realized_volatility(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate realized volatility for multiple windows.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with volatility features added
        """
        df = df.copy()
        
        # Calculate hourly returns
        df["hourly_return"] = df[price_col].pct_change()
        
        for window in self.vol_windows:
            # Realized volatility (annualized)
            df[f"realized_vol_{window}h"] = (
                df["hourly_return"].rolling(window=window).std() * np.sqrt(365 * 24)
            )
            
            # Parkison volatility (using high-low range)
            if "high" in df.columns and "low" in df.columns:
                log_hl = np.log(df["high"] / df["low"])
                df[f"parkinson_vol_{window}h"] = (
                    np.sqrt(log_hl.rolling(window=window).mean() / (4 * np.log(2)))
                )
        
        return df
    
    def calculate_price_momentum(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate price momentum indicators.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with momentum features added
        """
        df = df.copy()
        
        # Simple moving averages
        for window in [6, 12, 24, 48, 72]:
            df[f"sma_{window}h"] = df[price_col].rolling(window=window).mean()
            df[f"ema_{window}h"] = df[price_col].ewm(span=window, adjust=False).mean()
        
        # Price distance from moving averages
        for window in [6, 12, 24, 48, 72]:
            df[f"dist_sma_{window}h"] = (df[price_col] - df[f"sma_{window}h"]) / df[f"sma_{window}h"]
            df[f"dist_ema_{window}h"] = (df[price_col] - df[f"ema_{window}h"]) / df[f"ema_{window}h"]
        
        # Rate of change
        for h in self.horizons:
            df[f"roc_{h}h"] = df[price_col].pct_change(h)
        
        return df
    
    def calculate_volatility_features(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate volatility-related features.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with volatility features added
        """
        df = df.copy()
        
        # True Range
        if "high" in df.columns and "low" in df.columns:
            df["tr1"] = df["high"] - df["low"]
            df["tr2"] = abs(df["high"] - df[price_col].shift(1))
            df["tr3"] = abs(df["low"] - df[price_col].shift(1))
            df["true_range"] = df[["tr1", "tr2", "tr3"]].max(axis=1)
            
            # Average True Range
            for window in [6, 12, 24]:
                df[f"atr_{window}h"] = df["true_range"].rolling(window=window).mean()
        
        # Bollinger Bands
        for window in [20, 50]:
            sma = df[price_col].rolling(window=window).mean()
            std = df[price_col].rolling(window=window).std()
            df[f"bb_upper_{window}h"] = sma + 2 * std
            df[f"bb_lower_{window}h"] = sma - 2 * std
            df[f"bb_position_{window}h"] = (df[price_col] - sma) / (2 * std)
        
        return df
    
    def calculate_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volume-based features.
        
        Args:
            df: DataFrame with volume data
            
        Returns:
            DataFrame with volume features added
        """
        df = df.copy()
        
        if "volume" not in df.columns:
            logger.warning("Volume column not found, skipping volume features")
            return df
        
        # Volume moving averages
        for window in [6, 12, 24, 48]:
            df[f"volume_sma_{window}h"] = df["volume"].rolling(window=window).mean()
            df[f"volume_ratio_{window}h"] = df["volume"] / df[f"volume_sma_{window}h"]
        
        # Volume trend
        df["volume_change"] = df["volume"].pct_change()
        
        # On-balance volume (OBV)
        df["obv"] = (np.sign(df["close"].diff()) * df["volume"]).cumsum()
        
        # Volume-weighted average price (VWAP)
        if "high" in df.columns and "low" in df.columns:
            typical_price = (df["high"] + df["low"] + df["close"]) / 3
            df["vwap"] = (typical_price * df["volume"]).cumsum() / df["volume"].cumsum()
            df["vwap_deviation"] = (df["close"] - df["vwap"]) / df["vwap"]
        
        return df
    
    def calculate_technical_indicators(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate technical indicators.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with technical indicators added
        """
        df = df.copy()
        
        # RSI
        for window in [6, 14, 24]:
            delta = df[price_col].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
            rs = gain / loss
            df[f"rsi_{window}h"] = 100 - (100 / (1 + rs))
        
        # MACD
        ema_12 = df[price_col].ewm(span=12, adjust=False).mean()
        ema_26 = df[price_col].ewm(span=26, adjust=False).mean()
        df["macd"] = ema_12 - ema_26
        df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
        df["macd_histogram"] = df["macd"] - df["macd_signal"]
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Calculate all price-based features.
        
        Args:
            df: DataFrame with OHLCV data
            price_col: Column name for price
            
        Returns:
            DataFrame with all features added
        """
        logger.info("Engineering price features...")
        
        df = self.calculate_returns(df, price_col)
        df = self.calculate_log_returns(df, price_col)
        df = self.calculate_realized_volatility(df, price_col)
        df = self.calculate_price_momentum(df, price_col)
        df = self.calculate_volatility_features(df, price_col)
        df = self.calculate_volume_features(df)
        df = self.calculate_technical_indicators(df, price_col)
        
        # Clean up intermediate columns
        if "hourly_return" in df.columns:
            df = df.drop(columns=["hourly_return"])
        if "tr1" in df.columns:
            df = df.drop(columns=["tr1", "tr2", "tr3"])
        
        feature_count = len([c for c in df.columns if c not in ["timestamp", "open", "high", "low", "close", "volume"]])
        logger.info(f"Engineered {feature_count} price features")
        
        return df


def engineer_price_features(df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
    """Convenience function to engineer all price features.
    
    Args:
        df: DataFrame with price data
        price_col: Column name for price
        
    Returns:
        DataFrame with all price features
    """
    engineer = PriceFeatureEngineer()
    return engineer.engineer_all_features(df, price_col)