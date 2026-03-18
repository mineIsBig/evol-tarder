"""Data validation utilities for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable

import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Custom exception for data validation errors."""
    pass


class DataValidator:
    """Validator for market data integrity."""
    
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price OHLCV data.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        
        # Check required columns
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check price logic: high >= max(open, close) >= low
        price_check = (
            (df["high"] >= df["open"]) &
            (df["high"] >= df["close"]) &
            (df["low"] <= df["open"]) &
            (df["low"] <= df["close"])
        )
        
        if not price_check.all():
            invalid_count = (~price_check).sum()
            self.errors.append(f"Price logic violated in {invalid_count} rows")
            return False
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if (df[col] <= 0).any():
                self.errors.append(f"Non-positive values in {col}")
                return False
        
        # Check for negative volume
        if (df["volume"] < 0).any():
            self.errors.append("Negative volume values found")
            return False
        
        # Warnings for suspicious data
        if (df["volume"] == 0).any():
            zero_vol_count = (df["volume"] == 0).sum()
            self.warnings.append(f"{zero_vol_count} rows with zero volume")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data.
        
        Args:
            df: DataFrame with funding data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        self.warnings = []
        
        required_columns = ["timestamp", "symbol", "funding_rate"]
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check funding rate range (typically -0.01 to 0.01)
        if (df["funding_rate"].abs() > 0.1).any():
            self.warnings.append("Extreme funding rates detected (>10%)")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data.
        
        Args:
            df: DataFrame with OI data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        
        required_columns = ["timestamp", "symbol", "open_interest"]
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        if df["open_interest"].isnull().any():
            self.errors.append("Null values in open_interest")
            return False
        
        # Check for negative OI
        if (df["open_interest"] < 0).any():
            self.errors.append("Negative open interest values")
            return False
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        
        required_columns = ["timestamp", "symbol", "side", "quantity", "price"]
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check side values
        valid_sides = {"long", "short"}
        invalid_sides = set(df["side"].unique()) - valid_sides
        if invalid_sides:
            self.errors.append(f"Invalid side values: {invalid_sides}")
            return False
        
        # Check for positive quantities
        if (df["quantity"] <= 0).any():
            self.errors.append("Non-positive liquidation quantities")
            return False
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data.
        
        Args:
            df: DataFrame with long/short data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        
        required_columns = [
            "timestamp", "symbol", "long_short_ratio",
            "long_account_pct", "short_account_pct"
        ]
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check percentage sums
        pct_sum = df["long_account_pct"] + df["short_account_pct"]
        if not np.allclose(pct_sum, 100, atol=0.1):
            self.warnings.append("Long + short account percentages don't sum to 100")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data.
        
        Args:
            df: DataFrame with taker flow data
            
        Returns:
            True if valid, False otherwise
        """
        self.errors = []
        
        required_columns = [
            "timestamp", "symbol", "buy_volume", "sell_volume", "buy_sell_ratio"
        ]
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for non-negative volumes
        if (df["buy_volume"] < 0).any() or (df["sell_volume"] < 0).any():
            self.errors.append("Negative volume values")
            return False
        
        return len(self.errors) == 0
    
    def check_data_gaps(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        expected_freq: str = "1H"
    ) -> List[datetime]:
        """Check for gaps in time series data.
        
        Args:
            df: DataFrame with timestamp column
            timestamp_col: Name of timestamp column
            expected_freq: Expected frequency (e.g., "1H", "1D")
            
        Returns:
            List of missing timestamps
        """
        if timestamp_col not in df.columns:
            logger.error(f"Timestamp column '{timestamp_col}' not found")
            return []
        
        # Sort by timestamp
        df_sorted = df.sort_values(timestamp_col)
        
        # Create expected range
        start_time = df_sorted[timestamp_col].min()
        end_time = df_sorted[timestamp_col].max()
        
        expected_times = pd.date_range(
            start=start_time,
            end=end_time,
            freq=expected_freq
        )
        
        # Find missing timestamps
        actual_times = set(df_sorted[timestamp_col])
        missing_times = [t for t in expected_times if t not in actual_times]
        
        if missing_times:
            logger.warning(f"Found {len(missing_times)} missing timestamps")
        
        return missing_times
    
    def check_duplicates(
        self,
        df: pd.DataFrame,
        subset: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Check for and return duplicate rows.
        
        Args:
            df: DataFrame to check
            subset: Columns to consider for duplicates
            
        Returns:
            DataFrame of duplicate rows
        """
        duplicates = df[df.duplicated(subset=subset, keep=False)]
        
        if len(duplicates) > 0:
            logger.warning(f"Found {len(duplicates)} duplicate rows")
        
        return duplicates
    
    def get_validation_report(self) -> Dict[str, Any]:
        """Get a summary of validation results.
        
        Returns:
            Dictionary with errors and warnings
        """
        return {
            "is_valid": len(self.errors) == 0,
            "errors": self.errors,
            "warnings": self.warnings
        }


def validate_dataframe(
    df: pd.DataFrame,
    validation_func: Callable[[pd.DataFrame], bool]
) -> bool:
    """Generic dataframe validation wrapper.
    
    Args:
        df: DataFrame to validate
        validation_func: Validation function to apply
        
    Returns:
        True if valid, False otherwise
    """
    try:
        return validation_func(df)
    except Exception as e:
        logger.error(f"Validation error: {e}")
        return False
