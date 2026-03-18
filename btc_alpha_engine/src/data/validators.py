"""Data validation utilities for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validate data quality and schema."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def get_errors(self) -> List[str]:
        """Get list of validation errors."""
        return self.errors
    
    def clear_errors(self):
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Price data is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values in OHLC
        ohlc_nulls = df[["open", "high", "low", "close"]].isnull().sum().sum()
        if ohlc_nulls > 0:
            self.errors.append(f"Found {ohlc_nulls} null values in OHLC data")
        
        # Check for negative prices
        for col in ["open", "high", "low", "close"]:
            if (df[col] <= 0).any():
                self.errors.append(f"Found non-positive values in {col}")
        
        # Check high >= low
        if (df["high"] < df["low"]).any():
            self.errors.append("Found high < low violations")
        
        # Check high >= open and high >= close
        if (df["high"] < df["open"]).any() or (df["high"] < df["close"]).any():
            self.errors.append("Found high < open or high < close violations")
        
        # Check low <= open and low <= close
        if (df["low"] > df["open"]).any() or (df["low"] > df["close"]).any():
            self.errors.append("Found low > open or low > close violations")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        nulls = df["funding_rate"].isnull().sum()
        if nulls > 0:
            self.errors.append(f"Found {nulls} null values in funding_rate")
        
        # Check for extreme values (funding rates typically between -1% and 1%)
        if (df["funding_rate"].abs() > 0.1).any():
            self.errors.append("Found extreme funding rate values (>10%)")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ["timestamp", "open_interest"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        nulls = df["open_interest"].isnull().sum()
        if nulls > 0:
            self.errors.append(f"Found {nulls} null values in open_interest")
        
        # Check for non-negative OI
        if (df["open_interest"] < 0).any():
            self.errors.append("Found negative open interest values")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Liquidation data is empty")
            return False
        
        required_columns = ["timestamp", "total_liquidation_usd"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        nulls = df["total_liquidation_usd"].isnull().sum()
        if nulls > 0:
            self.errors.append(f"Found {nulls} null values in total_liquidation_usd")
        
        # Check for non-negative values
        if (df["total_liquidation_usd"] < 0).any():
            self.errors.append("Found negative liquidation values")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = ["timestamp", "long_short_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        nulls = df["long_short_ratio"].isnull().sum()
        if nulls > 0:
            self.errors.append(f"Found {nulls} null values in long_short_ratio")
        
        # Check for positive ratios
        if (df["long_short_ratio"] <= 0).any():
            self.errors.append("Found non-positive long_short_ratio values")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Taker flow data is empty")
            return False
        
        required_columns = ["timestamp", "buy_volume", "sell_volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        for col in ["buy_volume", "sell_volume"]:
            nulls = df[col].isnull().sum()
            if nulls > 0:
                self.errors.append(f"Found {nulls} null values in {col}")
        
        # Check for non-negative volumes
        if (df["buy_volume"] < 0).any() or (df["sell_volume"] < 0).any():
            self.errors.append("Found negative volume values")
        
        return len(self.errors) == 0
