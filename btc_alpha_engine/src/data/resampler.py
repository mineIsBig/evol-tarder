"""Data resampling utilities for aligning to hourly UTC."""
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union

import pandas as pd
import numpy as np

from src.common.logging import get_logger
from src.common.types import MarketData


logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def align_to_hourly(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> pd.DataFrame:
        """Align timestamps to hourly UTC boundaries."""
        df = df.copy()
        
        # Ensure timestamp is datetime
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Round down to nearest hour
        df[timestamp_col] = df[timestamp_col].dt.floor("H")
        
        return df
    
    def deduplicate_by_timestamp(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp",
        method: str = "last"
    ) -> pd.DataFrame:
        """Remove duplicate timestamps, keeping first or last."""
        if method == "last":
            return df.drop_duplicates(subset=[timestamp_col], keep="last")
        else:
            return df.drop_duplicates(subset=[timestamp_col], keep="first")
    
    def fill_missing_hours(
        self, 
        df: pd.DataFrame, 
        timestamp_col: str = "timestamp",
        value_cols: Optional[List[str]] = None,
        method: str = "ffill"
    ) -> pd.DataFrame:
        """Fill missing hourly timestamps."""
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df = df.set_index(timestamp_col)
        
        # Create complete hourly index
        full_index = pd.date_range(
            start=df.index.min(),
            end=df.index.max(),
            freq="H"
        )
        
        # Reindex
        df = df.reindex(full_index)
        
        # Fill missing values
        if method == "ffill":
            df = df.ffill()
        elif method == "bfill":
            df = df.bfill()
        elif method == "interpolate":
            df = df.interpolate(method="linear")
        elif method == "zero":
            df = df.fillna(0)
        
        # Reset index
        df = df.reset_index()
        df = df.rename(columns={"index": timestamp_col})
        
        return df
    
    def merge_datasets(
        self,
        price_df: pd.DataFrame,
        funding_df: Optional[pd.DataFrame] = None,
        oi_df: Optional[pd.DataFrame] = None,
        liquidation_df: Optional[pd.DataFrame] = None,
        long_short_df: Optional[pd.DataFrame] = None,
        taker_flow_df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        """Merge multiple datasets on timestamp."""
        # Start with price data
        merged = price_df.copy()
        
        # Add funding data
        if funding_df is not None and not funding_df.empty:
            funding_df = funding_df[["timestamp", "funding_rate", "mark_price", "index_price", "open_interest"]]
            funding_df = funding_df.rename(columns={
                "open_interest": "funding_oi"
            })
            merged = merged.merge(funding_df, on="timestamp", how="left")
        
        # Add OI data
        if oi_df is not None and not oi_df.empty:
            oi_df = oi_df[["timestamp", "open_interest", "volume", "price"]]
            oi_df = oi_df.rename(columns={
                "open_interest": "coinglass_oi",
                "volume": "oi_volume",
                "price": "oi_price"
            })
            merged = merged.merge(oi_df, on="timestamp", how="left")
        
        # Add liquidation data
        if liquidation_df is not None and not liquidation_df.empty:
            liquidation_agg = liquidation_df.groupby("timestamp").agg({
                "quantity": "sum",
                "price": "mean"
            }).reset_index()
            liquidation_agg = liquidation_agg.rename(columns={
                "quantity": "liquidation_quantity",
                "price": "liquidation_price"
            })
            merged = merged.merge(liquidation_agg, on="timestamp", how="left")
            merged["liquidation_quantity"] = merged["liquidation_quantity"].fillna(0)
        
        # Add long/short data
        if long_short_df is not None and not long_short_df.empty:
            ls_cols = ["timestamp", "long_short_ratio", "long_account_pct", 
                      "short_account_pct", "long_position_pct", "short_position_pct"]
            available_cols = [c for c in ls_cols if c in long_short_df.columns]
            long_short_df = long_short_df[available_cols]
            merged = merged.merge(long_short_df, on="timestamp", how="left")
        
        # Add taker flow data
        if taker_flow_df is not None and not taker_flow_df.empty:
            tf_cols = ["timestamp", "buy_volume", "sell_volume", "buy_sell_ratio"]
            available_cols = [c for c in tf_cols if c in taker_flow_df.columns]
            taker_flow_df = taker_flow_df[available_cols]
            merged = merged.merge(taker_flow_df, on="timestamp", how="left")
        
        return merged
    
    def validate_alignment(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> bool:
        """Validate that data is properly aligned to hourly timestamps."""
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Check if all timestamps are on the hour
        is_on_hour = df[timestamp_col].dt.minute == 0
        is_on_hour &= df[timestamp_col].dt.second == 0
        
        off_hour_count = (~is_on_hour).sum()
        if off_hour_count > 0:
            logger.warning(f"Found {off_hour_count} timestamps not on the hour")
            return False
        
        # Check for gaps
        timestamps = df[timestamp_col].sort_values()
        diffs = timestamps.diff().dropna()
        
        expected_diff = timedelta(hours=1)
        gap_count = (diffs != expected_diff).sum()
        
        if gap_count > 0:
            logger.warning(f"Found {gap_count} gaps in hourly data")
            return False
        
        return True