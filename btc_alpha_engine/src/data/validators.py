"""Data validation utilities for ingested data."""
from typing import Any, Dict, List, Optional, Type, Callable
from datetime import datetime
import pandas as pd

from src.common.logging_config import get_logger


logger = get_logger(__name__)


class ValidationError(Exception):
    """Exception raised for data validation errors."""
    pass


class DataValidator:
    """Validator for financial data schemas."""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def validate_price_bar(self, data: Dict[str, Any]) -> bool:
        """Validate price bar data."""
        required_fields = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        return self._validate_schema(data, required_fields)
    
    def validate_funding_data(self, data: Dict[str, Any]) -> bool:
        """Validate funding rate data."""
        required_fields = ['timestamp', 'funding_rate']
        return self._validate_schema(data, required_fields)
    
    def validate_oi_data(self, data: Dict[str, Any]) -> bool:
        """Validate open interest data."""
        required_fields = ['timestamp', 'open_interest']
        return self._validate_schema(data, required_fields)
    
    def validate_liquidation_data(self, data: Dict[str, Any]) -> bool:
        """Validate liquidation data."""
        required_fields = ['timestamp', 'long_liquidations', 'short_liquidations']
        return self._validate_schema(data, required_fields)
    
    def validate_long_short_ratio(self, data: Dict[str, Any]) -> bool:
        """Validate long/short ratio data."""
        required_fields = ['timestamp', 'long_ratio', 'short_ratio']
        return self._validate_schema(data, required_fields)
    
    def validate_taker_flow(self, data: Dict[str, Any]) -> bool:
        """Validate taker buy/sell flow data."""
        required_fields = ['timestamp', 'buy_volume', 'sell_volume']
        return self._validate_schema(data, required_fields)
    
    def _validate_schema(self, data: Dict[str, Any], required_fields: List[str]) -> bool:
        """Validate that data contains all required fields."""
        self.errors = []
        
        for field in required_fields:
            if field not in data:
                self.errors.append(f"Missing required field: {field}")
            elif data[field] is None:
                self.errors.append(f"Null value for field: {field}")
        
        if self.errors:
            logger.warning(f"Validation errors: {self.errors}")
            return False
        
        return True
    
    def validate_dataframe(self, df: pd.DataFrame, required_columns: List[str],
                          timestamp_col: str = 'timestamp') -> pd.DataFrame:
        """Validate a DataFrame and return cleaned version."""
        if df.empty:
            logger.warning("Empty DataFrame provided")
            return df
        
        # Check required columns
        missing_cols = set(required_columns) - set(df.columns)
        if missing_cols:
            raise ValidationError(f"Missing required columns: {missing_cols}")
        
        # Check for nulls in required columns
        null_counts = df[required_columns].isnull().sum()
        if null_counts.any():
            logger.warning(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
            # Drop rows with nulls in required columns
            df = df.dropna(subset=required_columns)
        
        # Validate timestamps
        if timestamp_col in df.columns:
            df = self._validate_timestamps(df, timestamp_col)
        
        # Remove duplicates
        if timestamp_col in df.columns:
            df = df.drop_duplicates(subset=[timestamp_col], keep='last')
        
        return df
    
    def _validate_timestamps(self, df: pd.DataFrame, timestamp_col: str) -> pd.DataFrame:
        """Validate and normalize timestamps."""
        try:
            # Convert to datetime if needed
            if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
                df[timestamp_col] = pd.to_datetime(df[timestamp_col])
            
            # Remove rows with invalid timestamps
            invalid_mask = df[timestamp_col].isna()
            if invalid_mask.any():
                logger.warning(f"Removing {invalid_mask.sum()} rows with invalid timestamps")
                df = df[~invalid_mask]
            
            # Sort by timestamp
            df = df.sort_values(timestamp_col)
            
        except Exception as e:
            logger.error(f"Error validating timestamps: {e}")
            raise ValidationError(f"Timestamp validation failed: {e}")
        
        return df
    
    def check_price_integrity(self, df: pd.DataFrame) -> pd.DataFrame:
        """Check price data for integrity issues."""
        if df.empty:
            return df
        
        required_cols = ['open', 'high', 'low', 'close']
        if not all(col in df.columns for col in required_cols):
            logger.warning("Missing price columns for integrity check")
            return df
        
        # Check OHLC logic: low <= open, close <= high
        invalid_mask = (
            (df['low'] > df['open']) |
            (df['low'] > df['close']) |
            (df['high'] < df['open']) |
            (df['high'] < df['close'])
        )
        
        if invalid_mask.any():
            logger.warning(f"Found {invalid_mask.sum()} rows with invalid OHLC logic")
            df = df[~invalid_mask]
        
        # Check for negative prices
        for col in required_cols:
            negative_mask = df[col] < 0
            if negative_mask.any():
                logger.warning(f"Found {negative_mask.sum()} rows with negative {col}")
                df = df[~negative_mask]
        
        # Check for zero prices
        zero_mask = (df['close'] == 0)
        if zero_mask.any():
            logger.warning(f"Found {zero_mask.sum()} rows with zero close price")
            df = df[~zero_mask]
        
        return df


def validate_and_clean_data(df: pd.DataFrame, data_type: str) -> pd.DataFrame:
    """Validate and clean data based on type."""
    validator = DataValidator()
    
    type_configs = {
        'price': {
            'required': ['timestamp', 'open', 'high', 'low', 'close', 'volume'],
            'check_integrity': True
        },
        'funding': {
            'required': ['timestamp', 'funding_rate'],
            'check_integrity': False
        },
        'oi': {
            'required': ['timestamp', 'open_interest'],
            'check_integrity': False
        },
        'liquidations': {
            'required': ['timestamp', 'long_liquidations', 'short_liquidations'],
            'check_integrity': False
        },
        'long_short': {
            'required': ['timestamp', 'long_ratio', 'short_ratio'],
            'check_integrity': False
        },
        'taker_flow': {
            'required': ['timestamp', 'buy_volume', 'sell_volume'],
            'check_integrity': False
        }
    }
    
    if data_type not in type_configs:
        raise ValidationError(f"Unknown data type: {data_type}")
    
    config = type_configs[data_type]
    df = validator.validate_dataframe(df, config['required'])
    
    if config.get('check_integrity'):
        df = validator.check_price_integrity(df)
    
    return df