"""Data validation utilities for BTC Alpha Engine."""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime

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
        """Validate price data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Price data DataFrame is empty")
            return False
        
        # Check required columns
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
        
        if self.errors:
            return False
        
        # Check for negative prices/volumes
        if (df['open'] < 0).any():
            self.errors.append("Found negative open prices")
        
        if (df['high'] < 0).any():
            self.errors.append("Found negative high prices")
        
        if (df['low'] < 0).any():
            self.errors.append("Found negative low prices")
        
        if (df['close'] < 0).any():
            self.errors.append("Found negative close prices")
        
        if (df['volume'] < 0).any():
            self.errors.append("Found negative volumes")
        
        # Check OHLC consistency
        if ((df['high'] < df['low']) | (df['high'] < df['open']) | (df['high'] < df['close'])).any():
            self.errors.append("High price is less than low/open/close in some rows")
        
        if ((df['low'] > df['high']) | (df['low'] > df['open']) | (df['low'] > df['close'])).any():
            self.errors.append("Low price is greater than high/open/close in some rows")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_funding_data(self, df: pd.DataFrame) -> bool:
        """Validate funding rate data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Funding data DataFrame is empty")
            return False
        
        # Check required columns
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
        
        if self.errors:
            return False
        
        # Check for negative open interest
        if (df['open_interest'] < 0).any():
            self.errors.append("Found negative open interest values")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_oi_data(self, df: pd.DataFrame) -> bool:
        """Validate open interest data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("OI data DataFrame is empty")
            return False
        
        # Check required columns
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
        
        if self.errors:
            return False
        
        # Check for negative values
        if (df['open_interest'] < 0).any():
            self.errors.append("Found negative open interest values")
        
        if (df['volume'] < 0).any():
            self.errors.append("Found negative volumes")
        
        if (df['price'] < 0).any():
            self.errors.append("Found negative prices")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_liquidation_data(self, df: pd.DataFrame) -> bool:
        """Validate liquidation data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Liquidation data DataFrame is empty")
            return False
        
        # Check required columns
        required_columns = ['timestamp', 'quantity', 'price']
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
        
        if self.errors:
            return False
        
        # Check for negative values
        if (df['quantity'] < 0).any():
            self.errors.append("Found negative liquidation quantities")
        
        if (df['price'] < 0).any():
            self.errors.append("Found negative liquidation prices")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_long_short_data(self, df: pd.DataFrame) -> bool:
        """Validate long/short ratio data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Long/short data DataFrame is empty")
            return False
        
        # Check required columns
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
        
        if self.errors:
            return False
        
        # Check percentage ranges (0-100)
        pct_columns = ['long_account_pct', 'short_account_pct', 'long_position_pct', 'short_position_pct']
        for col in pct_columns:
            if ((df[col] < 0) | (df[col] > 100)).any():
                self.errors.append(f"Column {col} has values outside 0-100 range")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_taker_flow_data(self, df: pd.DataFrame) -> bool:
        """Validate taker flow data DataFrame."""
        self.clear_errors()
        
        if df.empty:
            self.errors.append("Taker flow data DataFrame is empty")
            return False
        
        # Check required columns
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
        
        if self.errors:
            return False
        
        # Check for negative volumes
        if (df['buy_volume'] < 0).any():
            self.errors.append("Found negative buy volumes")
        
        if (df['sell_volume'] < 0).any():
            self.errors.append("Found negative sell volumes")
        
        # Check timestamp ordering
        if not df['timestamp'].is_monotonic_increasing:
            self.errors.append("Timestamps are not in ascending order")
        
        return len(self.errors) == 0
    
    def validate_data_alignment(self, dfs: Dict[str, pd.DataFrame], tolerance_minutes: int = 5) -> bool:
        """Validate that all dataframes have aligned timestamps."""
        self.clear_errors()
        
        if not dfs:
            self.errors.append("No dataframes provided for alignment check")
            return False
        
        # Get reference timestamps (use the first dataframe)
        ref_df_name = list(dfs.keys())[0]
        ref_timestamps = dfs[ref_df_name]['timestamp'].values
        
        # Check alignment for all other dataframes
        for name, df in dfs.items():
            if name == ref_df_name:
                continue
                
            if 'timestamp' not in df.columns:
                self.errors.append(f"DataFrame {name} missing timestamp column")
                continue
            
            # Check that timestamps are roughly aligned
            timestamps = df['timestamp'].values
            if len(timestamps) != len(ref_timestamps):
                self.errors.append(f"DataFrame {name} has different length ({len(timestamps)}) than reference ({len(ref_timestamps)})")
                continue
            
            # Check timestamp differences
            time_diffs = np.abs(timestamps - ref_timestamps)
            max_diff_minutes = np.max(time_diffs) / np.timedelta64(1, 'm')
            
            if max_diff_minutes > tolerance_minutes:
                self.errors.append(f"DataFrame {name} timestamps differ by more than {tolerance_minutes} minutes from reference")
        
        return len(self.errors) == 0
