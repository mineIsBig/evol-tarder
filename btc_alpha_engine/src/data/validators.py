"""Data validation utilities for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.validation_rules = {
            "price": {
                "min_value": 0.0,
                "max_value": 1_000_000.0,
                "max_change_pct": 50.0,  # Max 50% change between bars
            },
            "volume": {
                "min_value": 0.0,
                "max_value": 1e12,
            },
            "funding_rate": {
                "min_value": -0.01,  # -1%
                "max_value": 0.01,   # +1%
            },
            "open_interest": {
                "min_value": 0.0,
                "max_value": 1e12,
            },
        }
    
    def validate_price_data(
        self, 
        df: pd.DataFrame,
        symbol: str = "BTC"
    ) -> Tuple[bool, List[str]]:
        """Validate price data (OHLCV)."""
        errors = []
        
        # Check required columns
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            errors.append(f"Missing required columns: {missing_cols}")
            return False, errors
        
        # Check for null values
        null_counts = df[required_cols].isnull().sum()
        if null_counts.any():
            errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check price ranges
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if col in df.columns:
                min_val = df[col].min()
                max_val = df[col].max()
                
                if min_val < self.validation_rules["price"]["min_value"]:
                    errors.append(f"{col} has values below minimum: {min_val}")
                
                if max_val > self.validation_rules["price"]["max_value"]:
                    errors.append(f"{col} has values above maximum: {max_val}")
        
        # Check OHLC logic
        if all(col in df.columns for col in ["open", "high", "low", "close"]):
            invalid_high = df[df["high"] < df[["open", "close"]].max(axis=1)]
            if not invalid_high.empty:
                errors.append(f"High is not highest in {len(invalid_high)} rows")
            
            invalid_low = df[df["low"] > df[["open", "close"]].min(axis=1)]
            if not invalid_low.empty:
                errors.append(f"Low is not lowest in {len(invalid_low)} rows")
        
        # Check volume
        if "volume" in df.columns:
            negative_volume = df[df["volume"] < 0]
            if not negative_volume.empty:
                errors.append(f"Negative volume in {len(negative_volume)} rows")
        
        # Check timestamp continuity
        if "timestamp" in df.columns:
            df_sorted = df.sort_values("timestamp")
            time_diffs = df_sorted["timestamp"].diff().dropna()
            
            if len(time_diffs) > 0:
                expected_diff = pd.Timedelta(hours=1)
                gaps = time_diffs[time_diffs > expected_diff * 1.5]
                
                if not gaps.empty:
                    errors.append(f"Found {len(gaps)} timestamp gaps > 1.5 hours")
        
        is_valid = len(errors) == 0
        if not is_valid:
            logger.warning(f"Price data validation failed for {symbol}: {errors}")
        
        return is_valid, errors
    
    def validate_funding_data(
        self, 
        df: pd.DataFrame,
        symbol: str = "BTC"
    ) -> Tuple[bool, List[str]]:
        """Validate funding rate data."""
        errors = []
        
        # Check required columns
        required_cols = ["timestamp", "funding_rate"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            errors.append(f"Missing required columns: {missing_cols}")
            return False, errors
        
        # Check funding rate range
        if "funding_rate" in df.columns:
            min_rate = df["funding_rate"].min()
            max_rate = df["funding_rate"].max()
            
            if min_rate < self.validation_rules["funding_rate"]["min_value"]:
                errors.append(f"Funding rate below minimum: {min_rate}")
            
            if max_rate > self.validation_rules["funding_rate"]["max_value"]:
                errors.append(f"Funding rate above maximum: {max_rate}")
        
        is_valid = len(errors) == 0
        if not is_valid:
            logger.warning(f"Funding data validation failed for {symbol}: {errors}")
        
        return is_valid, errors
    
    def validate_oi_data(
        self, 
        df: pd.DataFrame,
        symbol: str = "BTC"
    ) -> Tuple[bool, List[str]]:
        """Validate open interest data."""
        errors = []
        
        # Check required columns
        required_cols = ["timestamp", "open_interest"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            errors.append(f"Missing required columns: {missing_cols}")
            return False, errors
        
        # Check OI range
        if "open_interest" in df.columns:
            min_oi = df["open_interest"].min()
            max_oi = df["open_interest"].max()
            
            if min_oi < self.validation_rules["open_interest"]["min_value"]:
                errors.append(f"Open interest below minimum: {min_oi}")
            
            if max_oi > self.validation_rules["open_interest"]["max_value"]:
                errors.append(f"Open interest above maximum: {max_oi}")
        
        is_valid = len(errors) == 0
        if not is_valid:
            logger.warning(f"OI data validation failed for {symbol}: {errors}")
        
        return is_valid, errors
    
    def validate_liquidation_data(
        self, 
        df: pd.DataFrame,
        symbol: str = "BTC"
    ) -> Tuple[bool, List[str]]:
        """Validate liquidation data."""
        errors = []
        
        # Check required columns
        required_cols = ["timestamp", "total_liquidation_usd"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            errors.append(f"Missing required columns: {missing_cols}")
            return False, errors
        
        # Check for negative values
        if "total_liquidation_usd" in df.columns:
            negative = df[df["total_liquidation_usd"] < 0]
            if not negative.empty:
                errors.append(f"Negative liquidation values in {len(negative)} rows")
        
        is_valid = len(errors) == 0
        if not is_valid:
            logger.warning(f"Liquidation data validation failed for {symbol}: {errors}")
        
        return is_valid, errors
    
    def validate_dataframe(
        self, 
        df: pd.DataFrame, 
        data_type: str,
        symbol: str = "BTC"
    ) -> Tuple[bool, List[str]]:
        """Validate a dataframe based on data type."""
        validators = {
            "price": self.validate_price_data,
            "funding": self.validate_funding_data,
            "oi": self.validate_oi_data,
            "liquidation": self.validate_liquidation_data,
        }
        
        validator = validators.get(data_type)
        if validator is None:
            return False, [f"Unknown data type: {data_type}"]
        
        return validator(df, symbol)
