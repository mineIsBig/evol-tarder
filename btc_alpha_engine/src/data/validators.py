"""Data validation utilities."""
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def get_errors(self) -> List[str]:
        """Get accumulated validation errors."""
        return self.errors.copy()
    
    def clear_errors(self):
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data (OHLCV)."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Price data is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values in critical columns
        for col in ["open", "high", "low", "close"]:
            if df[col].isnull().any():
                self.errors.append(f"Null values found in {col}")
                return False
        
        # Check OHLC logic
        if (df["high"] < df["low"]).any():
            self.errors.append("High is less than low in some rows")
            return False
        
        if (df["high"] < df["open"]).any() or (df["high"] < df["close"]).any():
            self.errors.append("High is not the highest value in some rows")
            return False
        
        if (df["low"] > df["open"]).any() or (df["low"] > df["close"]).any():
            self.errors.append("Low is not the lowest value in some rows")
            return False
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if (df[col] <= 0).any():
                self.errors.append(f"Non-positive values found in {col}")
                return False
        
        # Check for timestamps
        if not pd.api.types.is_datetime64_any_dtype(df["timestamp"]):
            self.errors.append("Timestamp column is not datetime type")
            return False
        
        # Check for duplicate timestamps
        if df["timestamp"].duplicated().any():
            self.errors.append("Duplicate timestamps found")
            return False
        
        return True
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "symbol", "funding_rate"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Funding rates should typically be in a reasonable range
        if (df["funding_rate"].abs() > 0.01).any():
            logger.warning("Some funding rates exceed 1%, please verify")
        
        return True
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ["timestamp", "symbol", "open_interest"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # OI should be non-negative
        if (df["open_interest"] < 0).any():
            self.errors.append("Negative open interest values found")
            return False
        
        return True
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Liquidation data is empty")
            return False
        
        required_columns = ["timestamp", "symbol"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        return True
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = ["timestamp", "symbol", "long_short_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Ratios should be reasonable
        if (df["long_short_ratio"] < 0).any():
            self.errors.append("Negative long/short ratios found")
            return False
        
        return True
    
    def validate_features(self, df: pd.DataFrame, required_features: List[str]) -> bool:
        """Validate feature DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Feature data is empty")
            return False
        
        # Check for required features
        missing = set(required_features) - set(df.columns)
        if missing:
            self.errors.append(f"Missing required features: {missing}")
            return False
        
        # Check for infinite values
        numeric_df = df.select_dtypes(include=[np.number])
        if np.isinf(numeric_df.values).any():
            self.errors.append("Infinite values found in features")
            return False
        
        # Check for all-NaN columns
        for col in df.columns:
            if df[col].isna().all():
                self.errors.append(f"Column {col} is all NaN")
                return False
        
        return True
    
    def check_data_gaps(self, df: pd.DataFrame, freq: str = "1H") -> List[Dict[str, Any]]:
        """Check for gaps in time series data."""
        if df.empty or "timestamp" not in df.columns:
            return []
        
        df = df.sort_values("timestamp")
        expected = pd.date_range(start=df["timestamp"].min(), 
                                end=df["timestamp"].max(), 
                                freq=freq)
        
        actual = df["timestamp"].unique()
        missing = set(expected) - set(actual)
        
        gaps = []
        for ts in sorted(missing):
            gaps.append({
                "timestamp": ts,
                "type": "missing",
            })
        
        return gaps
