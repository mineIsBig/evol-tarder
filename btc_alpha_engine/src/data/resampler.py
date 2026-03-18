#!/usr/bin/env python3
"""Data resampling utilities for BTC Alpha Engine."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import pandas as pd

from src.common.log_config import get_logger

logger = get_logger(__name__)


def align_to_hourly_utc(timestamps: List[datetime]) -> List[datetime]:
    """Align timestamps to hourly UTC boundaries."""
    return [ts.replace(minute=0, second=0, microsecond=0) for ts in timestamps]


def resample_to_hourly(data: List[Dict[str, Any]], timestamp_key: str = "t") -> pd.DataFrame:
    """Resample data to hourly frequency."""
    if not data:
        return pd.DataFrame()
    
    # Convert to DataFrame
    df = pd.DataFrame(data)
    
    # Convert timestamp to datetime
    df['timestamp'] = pd.to_datetime(df[timestamp_key], unit='ms', utc=True)
    df['timestamp'] = df['timestamp'].dt.floor('H')
    
    # Set timestamp as index
    df.set_index('timestamp', inplace=True)
    
    # Resample to hourly
    df_resampled = df.resample('1H').last()
    
    return df_resampled


def merge_data_sources(data_sources: Dict[str, pd.DataFrame], 
                       how: str = "outer") -> pd.DataFrame:
    """Merge multiple data sources on timestamp index."""
    if not data_sources:
        return pd.DataFrame()
    
    # Start with the first data source
    merged = None
    for name, df in data_sources.items():
        if df.empty:
            logger.warning(f"Data source {name} is empty, skipping")
            continue
            
        if merged is None:
            merged = df.copy()
            merged.columns = [f"{name}_{col}" for col in merged.columns]
        else:
            df_copy = df.copy()
            df_copy.columns = [f"{name}_{col}" for col in df_copy.columns]
            merged = merged.join(df_copy, how=how)
    
    if merged is None:
        return pd.DataFrame()
    
    return merged


def fill_missing_hours(df: pd.DataFrame, method: str = "ffill") -> pd.DataFrame:
    """Fill missing hours in the data."""
    if df.empty:
        return df
    
    # Create complete hourly index
    start_time = df.index.min()
    end_time = df.index.max()
    complete_index = pd.date_range(start=start_time, end=end_time, freq='H', tz='UTC')
    
    # Reindex to complete index
    df_complete = df.reindex(complete_index)
    
    # Fill missing values
    if method == "ffill":
        df_complete = df_complete.fillna(method='ffill')
    elif method == "interpolate":
        df_complete = df_complete.interpolate(method='linear')
    
    return df_complete


def detect_and_handle_duplicates(df: pd.DataFrame, keep: str = "last") -> pd.DataFrame:
    """Detect and handle duplicate timestamps."""
    if df.empty:
        return df
    
    duplicates = df.index.duplicated(keep=keep)
    if duplicates.any():
        logger.warning(f"Found {duplicates.sum()} duplicate timestamps, keeping {keep}")
        df = df[~df.index.duplicated(keep=keep)]
    
    return df


def validate_hourly_alignment(df: pd.DataFrame) -> bool:
    """Validate that DataFrame is aligned to hourly boundaries."""
    if df.empty:
        return True
    
    # Check if all timestamps are at the start of the hour
    for ts in df.index:
        if ts.minute != 0 or ts.second != 0 or ts.microsecond != 0:
            logger.error(f"Timestamp {ts} is not aligned to hourly boundary")
            return False
    
    return True


def create_aligned_dataset(data_dict: Dict[str, List[Dict]], 
                           start_time: Optional[datetime] = None,
                           end_time: Optional[datetime] = None) -> pd.DataFrame:
    """Create a fully aligned dataset from multiple data sources."""
    resampled_data = {}
    
    for name, data in data_dict.items():
        if not data:
            logger.warning(f"No data for {name}")
            continue
        
        # Resample to hourly
        df = resample_to_hourly(data)
        
        # Filter by time range if specified
        if start_time:
            df = df[df.index >= start_time]
        if end_time:
            df = df[df.index <= end_time]
        
        # Handle duplicates
        df = detect_and_handle_duplicates(df)
        
        resampled_data[name] = df
    
    # Merge all data sources
    merged = merge_data_sources(resampled_data)
    
    # Fill missing hours
    merged = fill_missing_hours(merged)
    
    # Validate alignment
    if not validate_hourly_alignment(merged):
        logger.error("Data alignment validation failed")
    
    return merged
