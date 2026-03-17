# src/data/resampler.py
"""Data resampling and alignment utilities for BTC Alpha Engine."""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataResampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self, target_interval: str = "1h"):
        self.target_interval = target_interval
    
    def resample_ohlc(self, df: pd.DataFrame, 
                     interval: str = "1h") -> pd.DataFrame:
        """Resample OHLC data to target interval.
        
        Args:
            df: DataFrame with datetime index and OHLCV columns
            interval: Target resampling interval (e.g., "1h", "4h", "1d")
        
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        # Ensure datetime index
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("DataFrame must have DatetimeIndex")
        
        # Resample OHLC
        resampled = df.resample(interval).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'quote_volume': 'sum',
            'trades': 'sum'
        })
        
        # Drop rows where all values are NaN
        resampled = resampled.dropna(how='all')
        
        return resampled
    
    def align_to_hourly(self, df: pd.DataFrame, 
                       fill_method: str = "ffill") -> pd.DataFrame:
        """Align data to hourly UTC timestamps.
        
        Args:
            df: DataFrame with datetime index
            fill_method: Method to fill missing values
        
        Returns:
            Aligned DataFrame with hourly frequency
        """
        if df.empty:
            return df
        
        # Ensure datetime index
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("DataFrame must have DatetimeIndex")
        
        # Create hourly index
        start_time = df.index.min().floor('H')
        end_time = df.index.max().ceil('H')
        hourly_index = pd.date_range(start=start_time, end=end_time, freq='H')
        
        # Reindex to hourly
        aligned = df.reindex(hourly_index, method=fill_method)
        
        return aligned
    
    def merge_data_sources(self, 
                          price_df: pd.DataFrame,
                          funding_df: Optional[pd.DataFrame] = None,
                          oi_df: Optional[pd.DataFrame] = None,
                          liquidation_df: Optional[pd.DataFrame] = None,
                          long_short_df: Optional[pd.DataFrame] = None,
                          taker_flow_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Merge multiple data sources into a single DataFrame.
        
        All data sources are aligned to the price data index.
        """
        if price_df.empty:
            raise ValueError("Price data is required")
        
        # Start with price data
        merged = price_df.copy()
        
        # Add prefix to price columns to avoid conflicts
        price_cols = [col for col in merged.columns if col not in ['symbol', 'timestamp']]
        merged = merged.rename(columns={col: f"price_{col}" for col in price_cols})
        
        # Merge other data sources
        if funding_df is not None and not funding_df.empty:
            funding_cols = [col for col in funding_df.columns if col not in ['symbol', 'timestamp']]
            funding_renamed = funding_df.rename(columns={col: f"funding_{col}" for col in funding_cols})
            merged = merged.join(funding_renamed, how='left')
        
        if oi_df is not None and not oi_df.empty:
            oi_cols = [col for col in oi_df.columns if col not in ['symbol', 'timestamp']]
            oi_renamed = oi_df.rename(columns={col: f"oi_{col}" for col in oi_cols})
            merged = merged.join(oi_renamed, how='left')
        
        if liquidation_df is not None and not liquidation_df.empty:
            liq_cols = [col for col in liquidation_df.columns if col not in ['symbol', 'timestamp']]
            liq_renamed = liquidation_df.rename(columns={col: f"liq_{col}" for col in liq_cols})
            merged = merged.join(liq_renamed, how='left')
        
        if long_short_df is not None and not long_short_df.empty:
            ls_cols = [col for col in long_short_df.columns if col not in ['symbol', 'timestamp']]
            ls_renamed = long_short_df.rename(columns={col: f"ls_{col}" for col in ls_cols})
            merged = merged.join(ls_renamed, how='left')
        
        if taker_flow_df is not None and not taker_flow_df.empty:
            flow_cols = [col for col in taker_flow_df.columns if col not in ['symbol', 'timestamp']]
            flow_renamed = taker_flow_df.rename(columns={col: f"flow_{col}" for col in flow_cols})
            merged = merged.join(flow_renamed, how='left')
        
        # Forward fill missing values (data is often published with delay)
        merged = merged.fillna(method='ffill', limit=3)
        
        return merged
    
    def create_uniform_grid(self, 
                           start_time: datetime,
                           end_time: datetime,
                           interval: str = "1h") -> pd.DatetimeIndex:
        """Create a uniform time grid for alignment."""
        return pd.date_range(start=start_time, end=end_time, freq=interval)
    
    def handle_missing_data(self, df: pd.DataFrame, 
                           max_gap_hours: int = 3) -> pd.DataFrame:
        """Handle missing data by forward filling up to max_gap_hours."""
        if df.empty:
            return df
        
        # Count consecutive NaNs
        df_filled = df.copy()
        
        for col in df.columns:
            if df[col].isnull().any():
                # Forward fill
                df_filled[col] = df[col].fillna(method='ffill', limit=max_gap_hours)
        
        return df_filled
    
    def detect_data_gaps(self, df: pd.DataFrame, 
                        expected_freq: str = "1h") -> List[Tuple[datetime, datetime]]:
        """Detect gaps in time series data.
        
        Returns:
            List of (start, end) tuples representing gaps
        """
        if df.empty or len(df) < 2:
            return []
        
        gaps = []
        expected_delta = pd.Timedelta(expected_freq)
        
        for i in range(1, len(df)):
            current_time = df.index[i]
            prev_time = df.index[i-1]
            actual_delta = current_time - prev_time
            
            if actual_delta > expected_delta * 1.5:  # Allow 50% tolerance
                gaps.append((prev_time, current_time))
        
        return gaps


def align_dataframes(dfs: Dict[str, pd.DataFrame], 
                    target_index: Optional[pd.DatetimeIndex] = None) -> Dict[str, pd.DataFrame]:
    """Align multiple DataFrames to a common index.
    
    Args:
        dfs: Dictionary of DataFrames to align
        target_index: Target index to align to (if None, uses intersection)
    
    Returns:
        Dictionary of aligned DataFrames
    """
    if not dfs:
        return {}
    
    # Find common index if not provided
    if target_index is None:
        indices = [set(df.index) for df in dfs.values() if not df.empty]
        if not indices:
            return dfs
        common_index = sorted(set.intersection(*indices))
        target_index = pd.DatetimeIndex(common_index)
    
    # Align all DataFrames
    aligned = {}
    for name, df in dfs.items():
        if df.empty:
            aligned[name] = df
        else:
            aligned[name] = df.reindex(target_index)
    
    return aligned
