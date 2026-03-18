import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data (OHLCV)."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Price data is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check OHLC logic
        invalid_ohlc = df[
            (df["high"] < df["low"]) |
            (df["high"] < df["open"]) |
            (df["high"] < df["close"]) |
            (df["low"] > df["open"]) |
            (df["low"] > df["close"])
        ]
        if not invalid_ohlc.empty:
            self.errors.append(f"Invalid OHLC logic in {len(invalid_ohlc)} rows")
        
        # Check for negative prices
        negative_prices = df[
            (df["open"] <= 0) |
            (df["high"] <= 0) |
            (df["low"] <= 0) |
            (df["close"] <= 0)
        ]
        if not negative_prices.empty:
            self.errors.append(f"Non-positive prices found in {len(negative_prices)} rows")
        
        # Check for negative volume
        negative_volume = df[df["volume"] < 0]
        if not negative_volume.empty:
            self.errors.append(f"Negative volume found in {len(negative_volume)} rows")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate", "mark_price", "index_price", "open_interest"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check for extreme funding rates (e.g., > 10% or < -10%)
        extreme_funding = df[
            (df["funding_rate"].abs() > 0.1)
        ]
        if not extreme_funding.empty:
            logger.warning(f"Extreme funding rates found in {len(extreme_funding)} rows")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.errors = []
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ["timestamp", "open_interest", "volume", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check for negative OI
        negative_oi = df[df["open_interest"] < 0]
        if not negative_oi.empty:
            self.errors.append(f"Negative open interest found in {len(negative_oi)} rows")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Liquidation data is empty")
            return False
        
        required_columns = ["timestamp", "total_liquidation_usd", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check for negative values
        negative_values = df[
            (df["total_liquidation_usd"] < 0) |
            (df["price"] < 0)
        ]
        if not negative_values.empty:
            self.errors.append(f"Negative values found in {len(negative_values)} rows")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = [
            "timestamp", "long_short_ratio", 
            "long_account_pct", "short_account_pct",
            "long_position_pct", "short_position_pct"
        ]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check percentages sum to approximately 100
        pct_sum = df["long_account_pct"] + df["short_account_pct"]
        invalid_sums = pct_sum[(pct_sum < 99) | (pct_sum > 101)]
        if not invalid_sums.empty:
            self.errors.append(f"Long/short percentages don't sum to 100 in {len(invalid_sums)} rows")
        
        return len(self.errors) == 0
    
    def get_errors(self) -> List[str]:
        """Get list of validation errors."""
        return self.errors
