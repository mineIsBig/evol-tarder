"""Data validation utilities for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality checks."""
    
    def __init__(self):
        self.errors = []
    
    def get_errors(self) -> List[str]:
        """Get list of validation errors."""
        return self.errors
    
    def clear_errors(self):
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data (OHLCV)."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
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
            return False
        
        # Check for negative prices
        price_cols = ["open", "high", "low", "close"]
        negative_prices = df[price_cols].min().min() < 0
        if negative_prices:
            self.errors.append("Negative prices found")
            return False
        
        # Check for zero volume
        zero_volume = (df["volume"] <= 0).any()
        if zero_volume:
            logger.warning("Zero or negative volume found in some rows")
        
        return True
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate", "mark_price", "index_price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check funding rate bounds (typically -1% to +1%)
        invalid_funding = df[
            (df["funding_rate"] < -0.01) | (df["funding_rate"] > 0.01)
        ]
        if not invalid_funding.empty:
            logger.warning(f"Extreme funding rates found in {len(invalid_funding)} rows")
        
        return True
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "open_interest", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check for negative OI
        negative_oi = (df["open_interest"] < 0).any()
        if negative_oi:
            self.errors.append("Negative open interest found")
            return False
        
        return True
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "side", "quantity", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check side values
        valid_sides = ["long", "short", "LONG", "SHORT", "Long", "Short"]
        invalid_sides = df[~df["side"].isin(valid_sides)]
        if not invalid_sides.empty:
            self.errors.append(f"Invalid side values: {invalid_sides['side'].unique()}")
            return False
        
        # Check for negative quantities
        negative_qty = (df["quantity"] < 0).any()
        if negative_qty:
            self.errors.append("Negative liquidation quantities found")
            return False
        
        return True
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "long_short_ratio", "long_account_pct", "short_account_pct"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check percentage bounds
        pct_cols = ["long_account_pct", "short_account_pct"]
        for col in pct_cols:
            if col in df.columns:
                invalid_pct = df[(df[col] < 0) | (df[col] > 1)]
                if not invalid_pct.empty:
                    self.errors.append(f"Invalid percentages in {col}: {invalid_pct[col].min()} to {invalid_pct[col].max()}")
                    return False
        
        return True
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker buy/sell flow data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("DataFrame is empty")
            return False
        
        required_columns = ["timestamp", "buy_volume", "sell_volume", "buy_sell_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            return False
        
        # Check for negative volumes
        negative_volumes = (df["buy_volume"] < 0).any() or (df["sell_volume"] < 0).any()
        if negative_volumes:
            self.errors.append("Negative volumes found")
            return False
        
        # Check ratio bounds
        invalid_ratio = df[(df["buy_sell_ratio"] < 0) | (df["buy_sell_ratio"] > 1)]
        if not invalid_ratio.empty:
            self.errors.append(f"Invalid buy/sell ratio values: {invalid_ratio['buy_sell_ratio'].min()} to {invalid_ratio['buy_sell_ratio'].max()}")
            return False
        
        return True
