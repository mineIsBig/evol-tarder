# src/data/validators.py
"""Data validation utilities for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Raised when data validation fails."""
    pass


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def validate_price_data(self, df: pd.DataFrame, symbol: str = "BTC") -> bool:
        """Validate price data for quality issues."""
        self.errors = []
        self.warnings = []
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.warnings.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check for negative prices
        for col in ['open', 'high', 'low', 'close']:
            if (df[col] < 0).any():
                self.errors.append(f"Negative values found in {col}")
        
        # Check for zero prices
        for col in ['open', 'high', 'low', 'close']:
            if (df[col] == 0).any():
                self.warnings.append(f"Zero values found in {col}")
        
        # Check OHLC logic
        invalid_ohlc = (
            (df['high'] < df['low']) |
            (df['high'] < df['open']) |
            (df['high'] < df['close']) |
            (df['low'] > df['open']) |
            (df['low'] > df['close'])
        )
        if invalid_ohlc.any():
            self.errors.append(f"Invalid OHLC logic in {invalid_ohlc.sum()} rows")
        
        # Check for extreme price changes (>50% in one bar)
        price_change = df['close'].pct_change().abs()
        extreme_changes = price_change > 0.5
        if extreme_changes.any():
            self.warnings.append(f"Extreme price changes (>50%) found in {extreme_changes.sum()} rows")
        
        # Check for duplicate timestamps
        if df.index.duplicated().any():
            self.errors.append(f"Duplicate timestamps found: {df.index[df.index.duplicated()].tolist()}")
        
        # Check for gaps in data
        if len(df) > 1:
            time_diff = df.index.to_series().diff().dropna()
            if not time_diff.empty:
                expected_diff = time_diff.mode().iloc[0] if not time_diff.mode().empty else pd.Timedelta(hours=1)
                gaps = time_diff > expected_diff * 2
                if gaps.any():
                    self.warnings.append(f"Data gaps found: {gaps.sum()} instances")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.errors = []
        self.warnings = []
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        if 'funding_rate' not in df.columns:
            self.errors.append("Missing funding_rate column")
            return False
        
        # Check for extreme funding rates (>1% per hour is suspicious)
        extreme_rates = df['funding_rate'].abs() > 0.01
        if extreme_rates.any():
            self.warnings.append(f"Extreme funding rates (>1%) found in {extreme_rates.sum()} rows")
        
        # Check for null values
        if df['funding_rate'].isnull().any():
            self.errors.append("Null values in funding_rate")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.errors = []
        self.warnings = []
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        if 'open_interest' not in df.columns:
            self.errors.append("Missing open_interest column")
            return False
        
        # Check for negative OI
        if (df['open_interest'] < 0).any():
            self.errors.append("Negative open interest values found")
        
        # Check for extreme OI changes (>100% in one bar)
        if len(df) > 1:
            oi_change = df['open_interest'].pct_change().abs()
            extreme_changes = oi_change > 1.0
            if extreme_changes.any():
                self.warnings.append(f"Extreme OI changes (>100%) found in {extreme_changes.sum()} rows")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.errors = []
        self.warnings = []
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_cols = ['quantity', 'price']
        for col in required_cols:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for negative values
        for col in required_cols:
            if (df[col] < 0).any():
                self.errors.append(f"Negative values in {col}")
        
        return len(self.errors) == 0
    
    def get_validation_report(self) -> Dict[str, Any]:
        """Get validation report."""
        return {
            "valid": len(self.errors) == 0,
            "errors": self.errors,
            "warnings": self.warnings,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings)
        }


def validate_dataframe(df: pd.DataFrame, 
                      validators: List[Callable[[pd.DataFrame], bool]]) -> bool:
    """Run multiple validators on a DataFrame."""
    all_valid = True
    for validator in validators:
        if not validator(df):
            all_valid = False
    return all_valid


def clean_price_data(df: pd.DataFrame) -> pd.DataFrame:
    """Clean price data by fixing common issues."""
    df = df.copy()
    
    # Remove rows with null prices
    price_cols = ['open', 'high', 'low', 'close']
    df = df.dropna(subset=price_cols)
    
    # Fix OHLC logic issues
    df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
    df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)
    
    # Remove duplicates
    df = df[~df.index.duplicated(keep='first')]
    
    # Sort by index
    df = df.sort_index()
    
    return df
