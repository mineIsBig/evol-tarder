"""Data validation utilities for BTC Alpha Engine."""
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data quality."""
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
        
        # Check for NaN values in OHLC
        ohlc_cols = ["open", "high", "low", "close"]
        nan_count = df[ohlc_cols].isna().sum().sum()
        if nan_count > 0:
            self.errors.append(f"Found {nan_count} NaN values in OHLC data")
        
        # Check for zero or negative prices
        for col in ohlc_cols:
            invalid_prices = (df[col] <= 0).sum()
            if invalid_prices > 0:
                self.errors.append(f"Found {invalid_prices} invalid prices in {col}")
        
        # Check logical consistency: high >= low, high >= open, high >= close, etc.
        invalid_high_low = (df["high"] < df["low"]).sum()
        if invalid_high_low > 0:
            self.errors.append(f"Found {invalid_high_low} bars where high < low")
        
        invalid_high = ((df["high"] < df["open"]) | (df["high"] < df["close"])).sum()
        if invalid_high > 0:
            self.errors.append(f"Found {invalid_high} bars where high is not max")
        
        invalid_low = ((df["low"] > df["open"]) | (df["low"] > df["close"])).sum()
        if invalid_low > 0:
            self.errors.append(f"Found {invalid_low} bars where low is not min")
        
        # Check for suspicious price jumps (>50% in one bar)
        price_changes = df["close"].pct_change().abs()
        suspicious_jumps = (price_changes > 0.5).sum()
        if suspicious_jumps > 0:
            logger.warning(f"Found {suspicious_jumps} suspicious price jumps >50%")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data quality."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate", "mark_price", "index_price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for NaN values
        nan_count = df.isna().sum().sum()
        if nan_count > 0:
            self.errors.append(f"Found {nan_count} NaN values in funding data")
        
        # Funding rates are typically small (e.g., 0.01% = 0.0001)
        # Check for suspiciously large values (>10%)
        large_funding = (df["funding_rate"].abs() > 0.10).sum()
        if large_funding > 0:
            logger.warning(f"Found {large_funding} funding rates >10%")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data quality."""
        self.errors = []
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ["timestamp", "open_interest", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for NaN values
        nan_count = df.isna().sum().sum()
        if nan_count > 0:
            self.errors.append(f"Found {nan_count} NaN values in OI data")
        
        # Check for negative OI
        negative_oi = (df["open_interest"] < 0).sum()
        if negative_oi > 0:
            self.errors.append(f"Found {negative_oi} negative OI values")
        
        # Check for OI spikes (>500% change)
        oi_changes = df["open_interest"].pct_change().abs()
        oi_spikes = (oi_changes > 5.0).sum()
        if oi_spikes > 0:
            logger.warning(f"Found {oi_spikes} OI spikes >500%")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data quality."""
        self.errors = []
        
        if df.empty:
            logger.warning("Liquidation data is empty (this may be normal for some periods)")
            return True
        
        required_columns = ["timestamp", "side", "quantity", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for NaN values
        nan_count = df.isna().sum().sum()
        if nan_count > 0:
            self.errors.append(f"Found {nan_count} NaN values in liquidation data")
        
        # Check for valid side values
        valid_sides = {"long", "short", "buy", "sell", "Long", "Short", "Buy", "Sell", "L", "S", "B", "A", "l", "s", "b", "a", 1, -1, "1", "-1", True, False, 0, "0", None, "", "L", "S", "B", "A", "l", "s", "b", "a"}
        invalid_sides = df[~df["side"].isin(valid_sides)].shape[0]
        if invalid_sides > 0:
            self.errors.append(f"Found {invalid_sides} invalid side values")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data quality."""
        self.errors = []
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = ["timestamp", "long_short_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for NaN values
        nan_count = df.isna().sum().sum()
        if nan_count > 0:
            self.errors.append(f"Found {nan_count} NaN values in long/short data")
        
        # Ratio should be positive
        negative_ratios = (df["long_short_ratio"] < 0).sum()
        if negative_ratios > 0:
            self.errors.append(f"Found {negative_ratios} negative ratios")
        
        return len(self.errors) == 0
    
    def get_errors(self) -> List[str]:
        """Get validation errors."""
        return self.errors