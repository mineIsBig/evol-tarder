"""Data validation utilities for BTC Alpha Engine."""
import pandas as pd
from typing import List, Dict, Any

from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validate data quality and integrity."""
    
    def __init__(self):
        self.errors = []
    
    def get_errors(self) -> List[str]:
        """Get validation errors."""
        return self.errors.copy()
    
    def clear_errors(self) -> None:
        """Clear validation errors."""
        self.errors.clear()
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Price data is empty")
            return False
        
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for negative prices or volume
        if (df['open'] < 0).any():
            self.errors.append("Found negative open prices")
        if (df['high'] < 0).any():
            self.errors.append("Found negative high prices")
        if (df['low'] < 0).any():
            self.errors.append("Found negative low prices")
        if (df['close'] < 0).any():
            self.errors.append("Found negative close prices")
        if (df['volume'] < 0).any():
            self.errors.append("Found negative volume")
        
        # Check for high < low
        if (df['high'] < df['low']).any():
            self.errors.append("Found high price less than low price")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ['timestamp', 'funding_rate', 'mark_price', 'index_price', 'open_interest']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ['timestamp', 'open_interest', 'volume', 'price']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for negative values
        if (df['open_interest'] < 0).any():
            self.errors.append("Found negative open interest")
        if (df['volume'] < 0).any():
            self.errors.append("Found negative volume")
        if (df['price'] < 0).any():
            self.errors.append("Found negative price")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Liquidation data is empty")
            return False
        
        required_columns = ['timestamp', 'total_liquidation_usd', 'avg_price']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for negative values
        if (df['total_liquidation_usd'] < 0).any():
            self.errors.append("Found negative liquidation USD")
        if (df['avg_price'] < 0).any():
            self.errors.append("Found negative average price")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = ['timestamp', 'long_short_ratio', 'long_account_pct', 'short_account_pct', 
                           'long_position_pct', 'short_position_pct']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for percentage values outside 0-100 range
        pct_columns = ['long_account_pct', 'short_account_pct', 'long_position_pct', 'short_position_pct']
        for col in pct_columns:
            if (df[col] < 0).any() or (df[col] > 100).any():
                self.errors.append(f"Column {col} has values outside 0-100 range")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Taker flow data is empty")
            return False
        
        required_columns = ['timestamp', 'buy_volume', 'sell_volume', 'buy_sell_ratio']
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
        
        if self.errors:
            return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"Column {col} has {count} null values")
        
        # Check for negative values
        if (df['buy_volume'] < 0).any():
            self.errors.append("Found negative buy volume")
        if (df['sell_volume'] < 0).any():
            self.errors.append("Found negative sell volume")
        
        return len(self.errors) == 0
