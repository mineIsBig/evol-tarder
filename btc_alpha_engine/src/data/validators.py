"""Data validation utilities for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional

import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def _add_error(self, message: str) -> None:
        """Add validation error."""
        self.errors.append(message)
        logger.warning("Validation error", message=message)
    
    def get_errors(self) -> List[str]:
        """Get list of validation errors."""
        return self.errors.copy()
    
    def clear_errors(self) -> None:
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data (OHLCV)."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("Price data is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check OHLC logic
        invalid_ohlc = (
            (df["high"] < df["low"]) |
            (df["high"] < df["open"]) |
            (df["high"] < df["close"]) |
            (df["low"] > df["open"]) |
            (df["low"] > df["close"])
        )
        
        if invalid_ohlc.any():
            count = invalid_ohlc.sum()
            self._add_error(f"Invalid OHLC logic in {count} rows")
            return False
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if (df[col] <= 0).any():
                self._add_error(f"Non-positive values in {col}")
                return False
        
        # Check for negative volume
        if (df["volume"] < 0).any():
            self._add_error("Negative volume values found")
            return False
        
        logger.info("Price data validation passed", rows=len(df))
        return True
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate", "mark_price", "index_price"]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check for negative prices
        price_cols = ["mark_price", "index_price"]
        for col in price_cols:
            if (df[col] <= 0).any():
                self._add_error(f"Non-positive values in {col}")
                return False
        
        logger.info("Funding data validation passed", rows=len(df))
        return True
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("OI data is empty")
            return False
        
        required_columns = ["timestamp", "open_interest", "price"]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check for non-positive values
        if (df["open_interest"] < 0).any():
            self._add_error("Negative open interest values found")
            return False
        
        if (df["price"] <= 0).any():
            self._add_error("Non-positive price values found")
            return False
        
        logger.info("OI data validation passed", rows=len(df))
        return True
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("Liquidation data is empty")
            return False
        
        required_columns = ["timestamp", "side", "quantity", "price"]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check for non-negative values
        if (df["quantity"] < 0).any():
            self._add_error("Negative quantity values found")
            return False
        
        if (df["price"] <= 0).any():
            self._add_error("Non-positive price values found")
            return False
        
        logger.info("Liquidation data validation passed", rows=len(df))
        return True
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("Long/short data is empty")
            return False
        
        required_columns = [
            "timestamp", "long_short_ratio", 
            "long_account_pct", "short_account_pct"
        ]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check percentage ranges
        pct_cols = ["long_account_pct", "short_account_pct"]
        for col in pct_cols:
            if (df[col] < 0).any() or (df[col] > 100).any():
                self._add_error(f"Percentage out of range in {col}")
                return False
        
        logger.info("Long/short data validation passed", rows=len(df))
        return True
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data."""
        self.clear_errors()
        
        if df.empty:
            self._add_error("Taker flow data is empty")
            return False
        
        required_columns = ["timestamp", "buy_volume", "sell_volume", "buy_sell_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self._add_error(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self._add_error(f"Null values found")
            return False
        
        # Check for non-negative volumes
        if (df["buy_volume"] < 0).any():
            self._add_error("Negative buy volume values found")
            return False
        
        if (df["sell_volume"] < 0).any():
            self._add_error("Negative sell volume values found")
            return False
        
        # Check ratio range
        if (df["buy_sell_ratio"] < 0).any() or (df["buy_sell_ratio"] > 1).any():
            self._add_error("Buy/sell ratio out of range [0, 1]")
            return False
        
        logger.info("Taker flow data validation passed", rows=len(df))
        return True