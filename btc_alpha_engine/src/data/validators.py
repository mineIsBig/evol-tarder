"""Data validation utilities for BTC Alpha Engine."""
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidationError(Exception):
    """Exception raised for data validation errors."""
    pass


class DataValidator:
    """Validator for market data integrity."""
    
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def validate_price_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate price data (OHLCV).
        
        Args:
            df: DataFrame with price data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_cols].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                if count / len(df) > 0.05:  # More than 5% nulls
                    self.errors.append(f"Column {col} has {count} null values ({count/len(df)*100:.1f}%)")
                else:
                    self.warnings.append(f"Column {col} has {count} null values")
        
        # Check OHLC logic
        ohlc_errors = df[
            (df["high"] < df["low"]) |
            (df["high"] < df["open"]) |
            (df["high"] < df["close"]) |
            (df["low"] > df["open"]) |
            (df["low"] > df["close"])
        ]
        
        if len(ohlc_errors) > 0:
            self.errors.append(f"Found {len(ohlc_errors)} rows with invalid OHLC logic")
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            negative = (df[col] <= 0).sum()
            if negative > 0:
                self.errors.append(f"Column {col} has {negative} non-positive values")
        
        # Check for negative volume
        negative_volume = (df["volume"] < 0).sum()
        if negative_volume > 0:
            self.errors.append(f"Volume has {negative_volume} negative values")
        
        # Check timestamp ordering
        if not df["timestamp"].is_monotonic_increasing:
            self.warnings.append("Timestamps are not strictly increasing")
        
        # Check for duplicate timestamps
        duplicates = df["timestamp"].duplicated().sum()
        if duplicates > 0:
            self.errors.append(f"Found {duplicates} duplicate timestamps")
        
        # Check for gaps in data (more than 1 hour between consecutive rows)
        if len(df) > 1:
            time_diffs = df["timestamp"].diff().dropna()
            expected_diff = pd.Timedelta(hours=1)
            gaps = (time_diffs > expected_diff * 1.5).sum()  # Allow 50% tolerance
            if gaps > 0:
                self.warnings.append(f"Found {gaps} gaps in timestamp sequence")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate funding rate data.
        
        Args:
            df: DataFrame with funding data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "symbol", "funding_rate"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values in critical columns
        null_counts = df[required_cols].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check funding rate range (typically -0.01 to 0.01)
        extreme_rates = df[
            (df["funding_rate"] < -0.01) | (df["funding_rate"] > 0.01)
        ]
        if len(extreme_rates) > 0:
            self.warnings.append(f"Found {len(extreme_rates)} extreme funding rates")
        
        # Check timestamp ordering
        if not df["timestamp"].is_monotonic_increasing:
            self.warnings.append("Timestamps are not strictly increasing")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate open interest data.
        
        Args:
            df: DataFrame with OI data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "symbol", "open_interest"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_cols].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for negative OI
        negative_oi = (df["open_interest"] < 0).sum()
        if negative_oi > 0:
            self.errors.append(f"Found {negative_oi} negative open interest values")
        
        # Check for zero OI (suspicious)
        zero_oi = (df["open_interest"] == 0).sum()
        if zero_oi > 0:
            self.warnings.append(f"Found {zero_oi} zero open interest values")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate liquidation data.
        
        Args:
            df: DataFrame with liquidation data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "symbol", "side", "quantity", "price"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check side values
        invalid_sides = df[~df["side"].isin(["long", "short"])].shape[0]
        if invalid_sides > 0:
            self.errors.append(f"Found {invalid_sides} invalid side values")
        
        # Check for negative quantities
        negative_qty = (df["quantity"] < 0).sum()
        if negative_qty > 0:
            self.errors.append(f"Found {negative_qty} negative quantities")
        
        # Check for negative prices
        negative_prices = (df["price"] <= 0).sum()
        if negative_prices > 0:
            self.errors.append(f"Found {negative_prices} non-positive prices")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate long/short ratio data.
        
        Args:
            df: DataFrame with long/short data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "symbol", "long_short_ratio"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check ratio range
        invalid_ratios = df[
            (df["long_short_ratio"] < 0) | (df["long_short_ratio"] > 100)
        ].shape[0]
        if invalid_ratios > 0:
            self.errors.append(f"Found {invalid_ratios} invalid long/short ratios")
        
        # Check percentage columns if present
        pct_cols = ["long_account_pct", "short_account_pct", "long_position_pct", "short_position_pct"]
        for col in pct_cols:
            if col in df.columns:
                invalid_pct = df[(df[col] < 0) | (df[col] > 100)].shape[0]
                if invalid_pct > 0:
                    self.errors.append(f"Column {col} has {invalid_pct} invalid percentage values")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate taker flow data.
        
        Args:
            df: DataFrame with taker flow data
            symbol: Trading symbol
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        # Check required columns
        required_cols = ["timestamp", "symbol", "buy_volume", "sell_volume", "buy_sell_ratio"]
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for negative volumes
        for col in ["buy_volume", "sell_volume"]:
            negative = (df[col] < 0).sum()
            if negative > 0:
                self.errors.append(f"Column {col} has {negative} negative values")
        
        # Check ratio range
        invalid_ratios = df[df["buy_sell_ratio"] < 0].shape[0]
        if invalid_ratios > 0:
            self.errors.append(f"Found {invalid_ratios} negative buy/sell ratios")
        
        return len(self.errors) == 0
    
    def get_validation_report(self) -> Dict[str, Any]:
        """Get validation report.
        
        Returns:
            Dictionary with errors and warnings
        """
        return {
            "valid": len(self.errors) == 0,
            "errors": self.errors,
            "warnings": self.warnings,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings)
        }


def validate_dataframe(df: pd.DataFrame, data_type: str, symbol: str = "BTC") -> Tuple[bool, Dict]:
    """Convenience function to validate a DataFrame.
    
    Args:
        df: DataFrame to validate
        data_type: Type of data (price, funding, oi, liquidation, long_short, taker_flow)
        symbol: Trading symbol
        
    Returns:
        Tuple of (is_valid, validation_report)
    """
    validator = DataValidator()
    
    validation_methods = {
        "price": validator.validate_price_data,
        "funding": validator.validate_funding_data,
        "oi": validator.validate_oi_data,
        "liquidation": validator.validate_liquidation_data,
        "long_short": validator.validate_long_short_data,
        "taker_flow": validator.validate_taker_flow_data
    }
    
    if data_type not in validation_methods:
        return False, {"error": f"Unknown data type: {data_type}"}
    
    is_valid = validation_methods[data_type](df, symbol)
    report = validator.get_validation_report()
    
    return is_valid, report