"""Data resampling utilities for BTC Alpha Engine."""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union

import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataResampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self, target_interval: str = "1h"):
        self.target_interval = target_interval
        self.target_timedelta = self._parse_interval(target_interval)
    
    def _parse_interval(self, interval: str) -> timedelta:
        """Parse interval string to timedelta."""
        unit = interval[-1]
        value = int(interval[:-1])
        
        if unit == "h":
            return timedelta(hours=value)
        elif unit == "m":
            return timedelta(minutes=value)
        elif unit == "d":
            return timedelta(days=value)
        else:
            raise ValueError(f"Unknown interval unit: {unit}")
    
    def resample_ohlc(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp",
        price_cols: List[str] = None,
        volume_col: str = "volume"
    ) -> pd.DataFrame:
        """Resample OHLCV data to target interval."""
        if price_cols is None:
            price_cols = ["open", "high", "low", "close"]
        
        # Ensure timestamp is datetime
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df = df.set_index(timestamp_col)
        
        # Resample
        agg_dict = {}
        
        if "open" in price_cols and "open" in df.columns:
            agg_dict["open"] = "first"
        if "high" in price_cols and "high" in df.columns:
            agg_dict["high"] = "max"
        if "low" in price_cols and "low" in df.columns:
            agg_dict["low"] = "min"
        if "close" in price_cols and "close" in df.columns:
            agg_dict["close"] = "last"
        if volume_col in df.columns:
            agg_dict[volume_col] = "sum"
        
        resampled = df.resample(self.target_interval).agg(agg_dict)
        resampled = resampled.dropna()
        
        # Reset index to get timestamp as column
        resampled = resampled.reset_index()
        
        return resampled
    
    def align_to_hourly(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp"
    ) -> pd.DataFrame:
        """Align timestamps to hourly boundaries."""
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Floor to hour
        df[timestamp_col] = df[timestamp_col].dt.floor("H")
        
        # Remove duplicates (keep last)
        df = df.drop_duplicates(subset=[timestamp_col], keep="last")
        
        return df
    
    def merge_data_sources(
        self, 
        dataframes: Dict[str, pd.DataFrame],
        timestamp_col: str = "timestamp",
        how: str = "outer"
    ) -> pd.DataFrame:
        """Merge multiple data sources on timestamp."""
        if not dataframes:
            return pd.DataFrame()
        
        # Start with first dataframe
        result = None
        
        for name, df in dataframes.items():
            if df.empty:
                continue
            
            # Add prefix to columns (except timestamp)
            df = df.copy()
            rename_cols = {col: f"{name}_{col}" for col in df.columns if col != timestamp_col}
            df = df.rename(columns=rename_cols)
            
            if result is None:
                result = df
            else:
                result = pd.merge(
                    result, 
                    df, 
                    on=timestamp_col, 
                    how=how
                )
        
        if result is None:
            return pd.DataFrame()
        
        # Sort by timestamp
        result = result.sort_values(timestamp_col)
        
        return result
    
    def fill_gaps(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp",
        method: str = "ffill",
        max_gap_hours: int = 3
    ) -> pd.DataFrame:
        """Fill gaps in time series data."""
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Create complete time index
        start_time = df[timestamp_col].min()
        end_time = df[timestamp_col].max()
        
        complete_index = pd.date_range(
            start=start_time, 
            end=end_time, 
            freq=self.target_interval
        )
        
        # Set timestamp as index
        df = df.set_index(timestamp_col)
        
        # Reindex to complete time range
        df = df.reindex(complete_index)
        
        # Fill gaps
        if method == "ffill":
            df = df.ffill()
        elif method == "bfill":
            df = df.bfill()
        elif method == "interpolate":
            df = df.interpolate(method="linear")
        
        # Reset index
        df = df.reset_index()
        df = df.rename(columns={"index": timestamp_col})
        
        return df
    
    def normalize_timestamps(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp",
        timezone: str = "UTC"
    ) -> pd.DataFrame:
        """Normalize timestamps to UTC."""
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col], utc=True)
        
        if timezone != "UTC":
            df[timestamp_col] = df[timestamp_col].dt.tz_convert(timezone)
        
        return df
    
    def create_aligned_dataset(
        self,
        price_df: pd.DataFrame,
        funding_df: Optional[pd.DataFrame] = None,
        oi_df: Optional[pd.DataFrame] = None,
        liquidation_df: Optional[pd.DataFrame] = None,
        long_short_df: Optional[pd.DataFrame] = None,
        taker_flow_df: Optional[pd.DataFrame] = None,
        timestamp_col: str = "timestamp"
    ) -> pd.DataFrame:
        """Create a fully aligned dataset from all data sources."""
        dataframes = {"price": price_df}
        
        if funding_df is not None and not funding_df.empty:
            dataframes["funding"] = funding_df
        
        if oi_df is not None and not oi_df.empty:
            dataframes["oi"] = oi_df
        
        if liquidation_df is not None and not liquidation_df.empty:
            dataframes["liquidation"] = liquidation_df
        
        if long_short_df is not None and not long_short_df.empty:
            dataframes["ls_ratio"] = long_short_df
        
        if taker_flow_df is not None and not taker_flow_df.empty:
            dataframes["taker"] = taker_flow_df
        
        # Align all to hourly
        aligned = {}
        for name, df in dataframes.items():
            df = self.align_to_hourly(df, timestamp_col)
            aligned[name] = df
        
        # Merge all
        merged = self.merge_data_sources(aligned, timestamp_col, how="outer")
        
        # Sort and fill gaps
        merged = merged.sort_values(timestamp_col)
        
        return merged
