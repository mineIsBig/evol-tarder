"""Data validation utilities."""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validate data quality and schema."""
    
    def __init__(self):
        self.validation_errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data DataFrame."""
        self.validation_errors = []
        
        # Check required columns
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        for col in required_cols:
            if col not in df.columns:
                self.validation_errors.append(f"Missing required column: {col}")
        
        if self.validation_errors:
            return False
        
        # Check for null values
        null_counts = df[required_cols].isnull().sum()
        if null_counts.any():
            self.validation_errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check price logic (high >= low, high >= close >= low, etc.)
        invalid_prices = df[
            (df['high'] < df['low']) |
            (df['high'] < df['open']) |
            (df['high'] < df['close']) |
            (df['low'] > df['open']) |
            (df['low'] > df['close'])
        ]
        if len(invalid_prices) > 0:
            self.validation_errors.append(f"Invalid price logic in {len(invalid_prices)} rows")
        
        # Check for negative prices
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            negative_prices = df[df[col] <= 0]
            if len(negative_prices) > 0:
                self.validation_errors.append(f"Negative or zero prices in column {col}: {len(negative_prices)} rows")
        
        # Check for negative volume
        negative_volume = df[df['volume'] < 0]
        if len(negative_volume) > 0:
            self.validation_errors.append(f"Negative volume: {len(negative_volume)} rows")
        
        return len(self.validation_errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.validation_errors = []
        
        required_cols = ['timestamp', 'funding_rate']
        for col in required_cols:
            if col not in df.columns:
                self.validation_errors.append(f"Missing required column: {col}")
        
        if self.validation_errors:
            return False
        
        # Check for extreme funding rates (> 1% per hour is suspicious)
        extreme_rates = df[df['funding_rate'].abs() > 0.01]
        if len(extreme_rates) > 0:
            logger.warning(f"Found {len(extreme_rates)} extreme funding rates")
        
        return len(self.validation_errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.validation_errors = []
        
        required_cols = ['timestamp', 'open_interest']
        for col in required_cols:
            if col not in df.columns:
                self.validation_errors.append(f"Missing required column: {col}")
        
        if self.validation_errors:
            return False
        
        # Check for negative OI
        negative_oi = df[df['open_interest'] < 0]
        if len(negative_oi) > 0:
            self.validation_errors.append(f"Negative open interest: {len(negative_oi)} rows")
        
        return len(self.validation_errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.validation_errors = []
        
        required_cols = ['timestamp', 'total_liquidation_usd']
        for col in required_cols:
            if col not in df.columns:
                self.validation_errors.append(f"Missing required column: {col}")
        
        if self.validation_errors:
            return False
        
        # Check for negative liquidations
        negative_liq = df[df['total_liquidation_usd'] < 0]
        if len(negative_liq) > 0:
            self.validation_errors.append(f"Negative liquidations: {len(negative_liq)} rows")
        
        return len(self.validation_errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.validation_errors = []
        
        required_cols = ['timestamp', 'long_short_ratio']
        for col in required_cols:
            if col not in df.columns:
                self.validation_errors.append(f"Missing required column: {col}")
        
        if self.validation_errors:
            return False
        
        # Check ratio bounds
        invalid_ratios = df[(df['long_short_ratio'] < 0) | (df['long_short_ratio'] > 100)]
        if len(invalid_ratios) > 0:
            self.validation_errors.append(f"Invalid long/short ratios: {len(invalid_ratios)} rows")
        
        return len(self.validation_errors) == 0
    
    def get_errors(self) -> List[str]:
        """Get validation errors."""
        return self.validation_errors
