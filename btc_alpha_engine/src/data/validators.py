"""Data validation utilities for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def get_errors(self) -> List[str]:
        """Return list of validation errors."""
        return self.errors
    
    def clear_errors(self) -> None:
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price OHLCV data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for nulls in critical columns
        for col in ["open", "high", "low", "close"]:
            if df[col].isnull().any():
                self.errors.append(f"Null values found in {col}")
                return False
        
        # Check OHLC logic
        if not (df["low"] <= df["high"]).all():
            self.errors.append("Low > High found in data")
            return False
        
        if not ((df["open"] >= df["low"]) & (df["open"] <= df["high"])).all():
            self.errors.append("Open outside Low-High range")
            return False
        
        if not ((df["close"] >= df["low"]) & (df["close"] <= df["high"])).all():
            self.errors.append("Close outside Low-High range")
            return False
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if (df[col] < 0).any():
                self.errors.append(f"Negative values in {col}")
                return False
        
        # Check for zero volume (warning only)
        if (df["volume"] < 0).any():
            self.errors.append("Negative volume found")
            return False
        
        return True
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "funding_rate", "mark_price", "index_price"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for nulls
        for col in required_cols:
            if df[col].isnull().any():
                self.errors.append(f"Null values found in {col}")
                return False
        
        # Check funding rate is within reasonable bounds (-1% to 1% per 8h)
        if (df["funding_rate"].abs() > 0.01).any():
            logger.warning("Extreme funding rates detected (>1%)")
        
        return True
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "open_interest", "price"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for nulls
        for col in required_cols:
            if df[col].isnull().any():
                self.errors.append(f"Null values found in {col}")
                return False
        
        # Check OI is positive
        if (df["open_interest"] < 0).any():
            self.errors.append("Negative open interest found")
            return False
        
        return True
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "total_liquidation_usd"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for nulls
        if df["total_liquidation_usd"].isnull().any():
            self.errors.append("Null values in total_liquidation_usd")
            return False
        
        # Check liquidations are non-negative
        if (df["total_liquidation_usd"] < 0).any():
            self.errors.append("Negative liquidation values found")
            return False
        
        return True
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "long_short_ratio", "long_account_pct", "short_account_pct"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check percentages sum to ~100
        pct_sum = df["long_account_pct"] + df["short_account_pct"]
        if not ((pct_sum > 99) & (pct_sum < 101)).all():
            logger.warning("Long + Short percentages don't sum to 100")
        
        return True
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker buy/sell flow data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ["timestamp", "buy_volume", "sell_volume", "buy_sell_ratio"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check volumes are non-negative
        if (df["buy_volume"] < 0).any() or (df["sell_volume"] < 0).any():
            self.errors.append("Negative volume found")
            return False
        
        # Check ratio is between 0 and 1
        if not ((df["buy_sell_ratio"] >= 0) & (df["buy_sell_ratio"] <= 1)).all():
            self.errors.append("Buy/sell ratio outside [0, 1] range")
            return False
        
        return True
