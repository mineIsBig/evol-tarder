"""Data validation utilities for the BTC Alpha Engine."""
from typing import Dict, List, Any
import pandas as pd

from src.common.logging import get_logger


logger = get_logger(__name__)


class DataValidator:
    """Validator for market data integrity."""
    
    def __init__(self):
        self.errors = []
    
    def get_errors(self) -> List[str]:
        """Get validation errors."""
        return self.errors.copy()
    
    def clear_errors(self) -> None:
        """Clear validation errors."""
        self.errors.clear()
    
    def validate_price_data(self, df: pd.DataFrame) -> bool:
        """Validate price data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Price data is empty")
            return False
        
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        # Check for negative prices/volumes
        if (df["open"] < 0).any():
            self.errors.append("Negative open prices found")
        if (df["high"] < 0).any():
            self.errors.append("Negative high prices found")
        if (df["low"] < 0).any():
            self.errors.append("Negative low prices found")
        if (df["close"] < 0).any():
            self.errors.append("Negative close prices found")
        if (df["volume"] < 0).any():
            self.errors.append("Negative volumes found")
        
        # Check for invalid OHLC relationships
        if ((df["high"] < df["low"]) | (df["high"] < df["open"]) | (df["high"] < df["close"])).any():
            self.errors.append("Invalid high prices (less than low/open/close)")
        if ((df["low"] > df["high"]) | (df["low"] > df["open"]) | (df["low"] > df["close"])).any():
            self.errors.append("Invalid low prices (greater than high/open/close)")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Funding data is empty")
            return False
        
        required_columns = ["timestamp", "funding_rate", "mark_price", "index_price", "open_interest"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("OI data is empty")
            return False
        
        required_columns = ["timestamp", "open_interest", "volume", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        # Check for negative values
        if (df["open_interest"] < 0).any():
            self.errors.append("Negative open interest values found")
        if (df["volume"] < 0).any():
            self.errors.append("Negative volumes found")
        if (df["price"] < 0).any():
            self.errors.append("Negative prices found")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Liquidation data is empty")
            return False
        
        required_columns = ["timestamp", "quantity", "price"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        # Check for negative values
        if (df["quantity"] < 0).any():
            self.errors.append("Negative liquidation quantities found")
        if (df["price"] < 0).any():
            self.errors.append("Negative liquidation prices found")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Long/short data is empty")
            return False
        
        required_columns = [
            "timestamp", "long_short_ratio", "long_account_pct", 
            "short_account_pct", "long_position_pct", "short_position_pct"
        ]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        # Check for invalid percentages (should be 0-100)
        pct_columns = ["long_account_pct", "short_account_pct", "long_position_pct", "short_position_pct"]
        for col in pct_columns:
            if ((df[col] < 0) | (df[col] > 100)).any():
                self.errors.append(f"Invalid percentage values in column: {col} (should be 0-100)")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Taker flow data is empty")
            return False
        
        required_columns = ["timestamp", "buy_volume", "sell_volume", "buy_sell_ratio"]
        for col in required_columns:
            if col not in df.columns:
                self.errors.append(f"Missing required column: {col}")
                return False
        
        # Check for null values
        null_counts = df[required_columns].isnull().sum()
        for col, count in null_counts.items():
            if count > 0:
                self.errors.append(f"{count} null values found in column: {col}")
        
        # Check for negative volumes
        if (df["buy_volume"] < 0).any():
            self.errors.append("Negative buy volumes found")
        if (df["sell_volume"] < 0).any():
            self.errors.append("Negative sell volumes found")
        
        return len(self.errors) == 0
