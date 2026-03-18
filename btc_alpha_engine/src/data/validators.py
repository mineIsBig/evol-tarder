"""Data validation utilities for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validator for market data quality."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def get_errors(self) -> List[str]:
        """Get validation errors."""
        return self.errors
    
    def clear_errors(self) -> None:
        """Clear validation errors."""
        self.errors = []
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data (OHLCV)."""
        self.clear_errors()
        
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        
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
        
        # Check logical constraints
        if (df['high'] < df['low']).any():
            self.errors.append("High price less than low price found")
        
        if (df['close'] < 0).any() or (df['open'] < 0).any():
            self.errors.append("Negative prices found")
        
        if (df['volume'] < 0).any():
            self.errors.append("Negative volume found")
        
        # Check for suspicious values
        if (df['volume'] == 0).all():
            self.errors.append("All volumes are zero")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        required_columns = ['timestamp', 'funding_rate', 'mark_price', 'index_price', 'open_interest']
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check reasonable funding rate range (-1% to 1% per hour)
        if (df['funding_rate'].abs() > 0.01).any():
            self.errors.append("Suspicious funding rate values (>1% per hour)")
        
        # Check mark/index price consistency
        price_diff = (df['mark_price'] - df['index_price']).abs() / df['index_price']
        if (price_diff > 0.05).any():  # >5% difference
            self.errors.append("Large mark/index price divergence found")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        required_columns = ['timestamp', 'open_interest', 'volume', 'price']
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check non-negative values
        if (df['open_interest'] < 0).any():
            self.errors.append("Negative open interest found")
        
        if (df['volume'] < 0).any():
            self.errors.append("Negative volume found")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        required_columns = ['timestamp', 'side', 'quantity', 'price']
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check side values
        valid_sides = ['long', 'short']
        if not df['side'].isin(valid_sides).all():
            self.errors.append("Invalid side values found (must be 'long' or 'short')")
        
        # Check non-negative values
        if (df['quantity'] < 0).any():
            self.errors.append("Negative quantity found")
        
        if (df['price'] <= 0).any():
            self.errors.append("Non-positive price found")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        required_columns = [
            'timestamp', 'long_short_ratio', 'long_account_pct', 
            'short_account_pct', 'long_position_pct', 'short_position_pct'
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
        
        # Check percentage constraints
        for col in ['long_account_pct', 'short_account_pct']:
            if (df[col] < 0).any() or (df[col] > 100).any():
                self.errors.append(f"Percentage out of range [0, 100]: {col}")
        
        for col in ['long_position_pct', 'short_position_pct']:
            if (df[col] < 0).any() or (df[col] > 100).any():
                self.errors.append(f"Percentage out of range [0, 100]: {col}")
        
        # Check account percentages sum to ~100%
        account_sum = df['long_account_pct'] + df['short_account_pct']
        if ((account_sum < 99) | (account_sum > 101)).any():
            self.errors.append("Long + short account percentages don't sum to ~100%")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data."""
        self.clear_errors()
        
        required_columns = ['timestamp', 'buy_volume', 'sell_volume', 'buy_sell_ratio']
        
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            self.errors.append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
        
        # Check non-negative volumes
        if (df['buy_volume'] < 0).any():
            self.errors.append("Negative buy volume found")
        
        if (df['sell_volume'] < 0).any():
            self.errors.append("Negative sell volume found")
        
        # Check ratio is in [0, 1]
        if (df['buy_sell_ratio'] < 0).any() or (df['buy_sell_ratio'] > 1).any():
            self.errors.append("Buy/sell ratio out of range [0, 1]")
        
        return len(self.errors) == 0
