"""Data resampling utilities for BTC Alpha Engine."""

from typing import List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime

from ..common.logging import get_logger


class Resampler:
    """Resample data to hourly UTC intervals."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def resample_to_hourly(
        self, 
        data: List[Dict[str, Any]], 
        timestamp_col: str = "timestamp",
        value_cols: List[str] = None
    ) -> pd.DataFrame:
        """Resample data to hourly UTC intervals."""
        if not data:
            return pd.DataFrame()
            
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Convert timestamp column
        df[timestamp_col] = pd.to_datetime(df[timestamp_col], utc=True)
        
        # Set timestamp as index
        df.set_index(timestamp_col, inplace=True)
        
        # Resample to hourly
        if value_cols:
            df = df[value_cols]
            
        df_hourly = df.resample("1H").last()
        
        # Forward fill missing values
        df_hourly = df_hourly.ffill()
        
        self.logger.info(f"Resampled {len(data)} records to {len(df_hourly)} hourly records")
        
        return df_hourly
    
    def align_dataframes(
        self, 
        dataframes: List[pd.DataFrame], 
        method: str = "outer"
    ) -> pd.DataFrame:
        """Align multiple DataFrames to common timestamps."""
        if not dataframes:
            return pd.DataFrame()
            
        if len(dataframes) == 1:
            return dataframes[0]
            
        # Start with first dataframe
        aligned = dataframes[0]
        
        # Join remaining dataframes
        for df in dataframes[1:]:
            aligned = aligned.join(df, how=method, rsuffix="_dup")
            
        # Drop duplicate columns
        aligned = aligned.loc[:, ~aligned.columns.duplicated()]
        
        # Forward fill missing values
        aligned = aligned.ffill()
        
        self.logger.info(f"Aligned {len(dataframes)} dataframes to {len(aligned)} rows")
        
        return aligned
    
    def fill_gaps(
        self, 
        df: pd.DataFrame, 
        method: str = "ffill",
        max_gap_hours: int = 3
    ) -> pd.DataFrame:
        """Fill gaps in time series data."""
        if df.empty:
            return df
            
        # Create complete hourly index
        full_index = pd.date_range(
            start=df.index.min(),
            end=df.index.max(),
            freq="1H",
            tz="UTC"
        )
        
        # Reindex to full range
        df_full = df.reindex(full_index)
        
        # Fill gaps
        if method == "ffill":
            df_filled = df_full.ffill(limit=max_gap_hours)
        elif method == "interpolate":
            df_filled = df_full.interpolate(method="linear", limit=max_gap_hours)
        else:
            df_filled = df_full.fillna(method=method, limit=max_gap_hours)
            
        # Log gap filling
        gaps_filled = df_filled.isna().sum().sum() - df.isna().sum().sum()
        if gaps_filled > 0:
            self.logger.info(f"Filled {gaps_filled} missing values")
            
        return df_filled
