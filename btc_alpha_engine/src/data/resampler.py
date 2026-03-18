"""Data resampling utilities for aligning time series to hourly UTC."""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable

import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataResampler:
    """Resample and align time series data to hourly UTC timestamps."""
    
    def __init__(self, target_freq: str = "1H"):
        self.target_freq = target_freq
    
    def align_to_hourly(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        value_cols: Optional[List[str]] = None,
        agg_func: str = "last"
    ) -> pd.DataFrame:
        """Align dataframe to hourly timestamps.
        
        Args:
            df: Input DataFrame
            timestamp_col: Name of timestamp column
            value_cols: Columns to resample (None = all numeric)
            agg_func: Aggregation function ('last', 'mean', 'sum', etc.)
            
        Returns:
            Resampled DataFrame
        """
        if timestamp_col not in df.columns:
            raise ValueError(f"Timestamp column '{timestamp_col}' not found")
        
        # Ensure timestamp is datetime
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Set timestamp as index
        df.set_index(timestamp_col, inplace=True)
        
        # Determine columns to resample
        if value_cols is None:
            value_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Resample
        resampled = df[value_cols].resample(self.target_freq).agg(agg_func)
        
        # Reset index to get timestamp back as column
        resampled.reset_index(inplace=True)
        
        logger.info(f"Resampled from {len(df)} to {len(resampled)} rows")
        
        return resampled
    
    def resample_ohlcv(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        target_freq: str = "1H"
    ) -> pd.DataFrame:
        """Resample OHLCV data to target frequency.
        
        Args:
            df: DataFrame with OHLCV columns
            timestamp_col: Timestamp column name
            target_freq: Target frequency string
            
        Returns:
            Resampled OHLCV DataFrame
        """
        if timestamp_col not in df.columns:
            raise ValueError(f"Timestamp column '{timestamp_col}' not found")
        
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df.set_index(timestamp_col, inplace=True)
        
        # Define OHLCV aggregation
        ohlcv_dict = {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum"
        }
        
        # Only include columns that exist
        agg_dict = {k: v for k, v in ohlcv_dict.items() if k in df.columns}
        
        resampled = df.resample(target_freq).agg(agg_dict)
        resampled.reset_index(inplace=True)
        
        return resampled
    
    def merge_dataframes(
        self,
        dataframes: Dict[str, pd.DataFrame],
        timestamp_col: str = "timestamp",
        how: str = "outer"
    ) -> pd.DataFrame:
        """Merge multiple dataframes on timestamp.
        
        Args:
            dataframes: Dictionary of {name: dataframe}
            timestamp_col: Timestamp column name
            how: Merge type ('outer', 'inner', 'left', 'right')
            
        Returns:
            Merged DataFrame
        """
        if not dataframes:
            return pd.DataFrame()
        
        # Start with first dataframe
        result = None
        
        for name, df in dataframes.items():
            if timestamp_col not in df.columns:
                logger.warning(f"Skipping {name}: no timestamp column")
                continue
            
            # Add prefix to avoid column name collisions
            df_copy = df.copy()
            df_copy.columns = [
                f"{name}_{col}" if col != timestamp_col else col
                for col in df_copy.columns
            ]
            
            if result is None:
                result = df_copy
            else:
                result = pd.merge(
                    result,
                    df_copy,
                    on=timestamp_col,
                    how=how
                )
        
        return result if result is not None else pd.DataFrame()
    
    def fill_gaps(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        method: str = "ffill",
        limit: Optional[int] = None
    ) -> pd.DataFrame:
        """Fill gaps in time series data.
        
        Args:
            df: DataFrame with potential gaps
            timestamp_col: Timestamp column name
            method: Fill method ('ffill', 'bfill', 'interpolate')
            limit: Maximum number of consecutive gaps to fill
            
        Returns:
            DataFrame with filled gaps
        """
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Create complete time index
        start_time = df[timestamp_col].min()
        end_time = df[timestamp_col].max()
        
        complete_index = pd.date_range(
            start=start_time,
            end=end_time,
            freq=self.target_freq
        )
        
        # Reindex to complete time range
        df.set_index(timestamp_col, inplace=True)
        df = df.reindex(complete_index)
        
        # Fill gaps
        if method == "ffill":
            df.fillna(method="ffill", limit=limit, inplace=True)
        elif method == "bfill":
            df.fillna(method="bfill", limit=limit, inplace=True)
        elif method == "interpolate":
            df.interpolate(method="time", limit=limit, inplace=True)
        
        # Reset index
        df.reset_index(inplace=True)
        df.rename(columns={"index": timestamp_col}, inplace=True)
        
        return df
    
    def normalize_timestamps(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        tz: str = "UTC"
    ) -> pd.DataFrame:
        """Normalize timestamps to UTC.
        
        Args:
            df: DataFrame with timestamps
            timestamp_col: Timestamp column name
            tz: Target timezone
            
        Returns:
            DataFrame with normalized timestamps
        """
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Convert to UTC
        if df[timestamp_col].dt.tz is None:
            df[timestamp_col] = df[timestamp_col].dt.tz_localize(tz)
        else:
            df[timestamp_col] = df[timestamp_col].dt.tz_convert(tz)
        
        return df
    
    def align_multiple_sources(
        self,
        sources: Dict[str, pd.DataFrame],
        timestamp_col: str = "timestamp",
        value_cols_map: Optional[Dict[str, List[str]]] = None
    ) -> pd.DataFrame:
        """Align multiple data sources to common hourly timestamps.
        
        Args:
            sources: Dictionary of {source_name: dataframe}
            timestamp_col: Timestamp column name
            value_cols_map: Optional mapping of source_name to value columns
            
        Returns:
            Aligned DataFrame with all sources
        """
        resampled_sources = {}
        
        for name, df in sources.items():
            if timestamp_col not in df.columns:
                logger.warning(f"Skipping {name}: no timestamp column")
                continue
            
            # Get value columns for this source
            if value_cols_map and name in value_cols_map:
                value_cols = value_cols_map[name]
            else:
                value_cols = None  # Use all numeric columns
            
            # Resample
            resampled = self.align_to_hourly(
                df,
                timestamp_col=timestamp_col,
                value_cols=value_cols,
                agg_func="last"
            )
            
            resampled_sources[name] = resampled
        
        # Merge all sources
        return self.merge_dataframes(resampled_sources, timestamp_col)


def resample_to_hourly(
    df: pd.DataFrame,
    timestamp_col: str = "timestamp",
    value_cols: Optional[List[str]] = None
) -> pd.DataFrame:
    """Convenience function to resample to hourly.
    
    Args:
        df: Input DataFrame
        timestamp_col: Timestamp column name
        value_cols: Columns to resample
        
    Returns:
        Hourly resampled DataFrame
    """
    resampler = DataResampler(target_freq="1H")
    return resampler.align_to_hourly(df, timestamp_col, value_cols)


def align_to_utc_hour(
    df: pd.DataFrame,
    timestamp_col: str = "timestamp"
) -> pd.DataFrame:
    """Align timestamps to UTC hour boundaries.
    
    Args:
        df: Input DataFrame
        timestamp_col: Timestamp column name
        
    Returns:
        DataFrame with UTC hourly timestamps
    """
    resampler = DataResampler(target_freq="1H")
    
    # Normalize to UTC
    df = resampler.normalize_timestamps(df, timestamp_col)
    
    # Floor to hour
    df[timestamp_col] = df[timestamp_col].dt.floor("H")
    
    return df
