"""Data resampling utilities for aligning data to hourly UTC."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Union
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class DataResampler:
    """Resampler for aligning all data to hourly UTC timestamps."""
    
    def __init__(self, target_interval: str = "1h"):
        self.target_interval = target_interval
        self.target_freq = self._parse_interval(target_interval)
    
    def _parse_interval(self, interval: str) -> str:
        """Parse interval string to pandas frequency.
        
        Args:
            interval: Interval string (e.g., "1h", "4h", "1d")
            
        Returns:
            Pandas frequency string
        """
        interval_map = {
            "1m": "1min",
            "5m": "5min",
            "15m": "15min",
            "30m": "30min",
            "1h": "1H",
            "4h": "4H",
            "8h": "8H",
            "12h": "12H",
            "1d": "1D"
        }
        return interval_map.get(interval, "1H")
    
    def _normalize_timestamp(self, ts: datetime) -> datetime:
        """Normalize timestamp to hourly UTC.
        
        Args:
            ts: Input timestamp
            
        Returns:
            Normalized timestamp (floor to hour)
        """
        return ts.replace(minute=0, second=0, microsecond=0)
    
    def resample_price_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample price data (OHLCV) to target interval.
        
        Args:
            df: DataFrame with columns [timestamp, open, high, low, close, volume]
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        # Ensure timestamp is datetime
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Resample OHLCV
        resampled = df.resample(self.target_freq).agg({
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
            "quote_volume": "sum" if "quote_volume" in df.columns else None,
            "trades": "sum" if "trades" in df.columns else None
        })
        
        # Remove None columns
        resampled = resampled.dropna(axis=1, how="all")
        
        # Reset index to get timestamp as column
        resampled.reset_index(inplace=True)
        
        # Remove rows with NaN in critical columns
        resampled = resampled.dropna(subset=["open", "high", "low", "close", "volume"])
        
        logger.info(f"Resampled price data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def resample_funding_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample funding rate data to target interval.
        
        Args:
            df: DataFrame with funding rate data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For funding rates, take the last value in each period
        resampled = df.resample(self.target_freq).agg({
            "funding_rate": "last",
            "mark_price": "last",
            "index_price": "last",
            "open_interest": "last",
            "symbol": "first"
        })
        
        resampled.reset_index(inplace=True)
        resampled = resampled.dropna(subset=["funding_rate"])
        
        logger.info(f"Resampled funding data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def resample_oi_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample open interest data to target interval.
        
        Args:
            df: DataFrame with OI data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For OI, take the last value in each period
        resampled = df.resample(self.target_freq).agg({
            "open_interest": "last",
            "volume": "sum",
            "price": "last",
            "symbol": "first"
        })
        
        resampled.reset_index(inplace=True)
        resampled = resampled.dropna(subset=["open_interest"])
        
        logger.info(f"Resampled OI data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def resample_liquidation_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample liquidation data to target interval.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Separate long and short liquidations
        df_long = df[df["side"] == "long"].copy()
        df_short = df[df["side"] == "short"].copy()
        
        # Aggregate by side
        resampled_long = df_long.resample(self.target_freq).agg({
            "quantity": "sum",
            "price": "mean",
            "symbol": "first"
        }) if not df_long.empty else pd.DataFrame()
        
        resampled_short = df_short.resample(self.target_freq).agg({
            "quantity": "sum",
            "price": "mean",
            "symbol": "first"
        }) if not df_short.empty else pd.DataFrame()
        
        # Combine
        resampled = pd.DataFrame(index=pd.date_range(
            start=df.index.min(), end=df.index.max(), freq=self.target_freq
        ))
        
        if not resampled_long.empty:
            resampled["long_liquidation_quantity"] = resampled_long["quantity"]
            resampled["long_liquidation_price"] = resampled_long["price"]
        
        if not resampled_short.empty:
            resampled["short_liquidation_quantity"] = resampled_short["quantity"]
            resampled["short_liquidation_price"] = resampled_short["price"]
        
        resampled = resampled.fillna(0)
        resampled["total_liquidation_quantity"] = (
            resampled.get("long_liquidation_quantity", 0) + 
            resampled.get("short_liquidation_quantity", 0)
        )
        
        resampled.reset_index(inplace=True)
        resampled.rename(columns={"index": "timestamp"}, inplace=True)
        
        logger.info(f"Resampled liquidation data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def resample_long_short_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample long/short ratio data to target interval.
        
        Args:
            df: DataFrame with long/short data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Take last value in each period
        resampled = df.resample(self.target_freq).agg({
            "long_short_ratio": "last",
            "long_account_pct": "last",
            "short_account_pct": "last",
            "long_position_pct": "last",
            "short_position_pct": "last",
            "symbol": "first"
        })
        
        resampled.reset_index(inplace=True)
        resampled = resampled.dropna(subset=["long_short_ratio"])
        
        logger.info(f"Resampled long/short data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def resample_taker_flow_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample taker flow data to target interval.
        
        Args:
            df: DataFrame with taker flow data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Sum volumes, recalculate ratio
        resampled = df.resample(self.target_freq).agg({
            "buy_volume": "sum",
            "sell_volume": "sum",
            "buy_notional": "sum",
            "sell_notional": "sum",
            "symbol": "first"
        })
        
        # Recalculate ratio
        resampled["buy_sell_ratio"] = resampled.apply(
            lambda row: row["buy_volume"] / row["sell_volume"] 
            if row["sell_volume"] > 0 else 1.0,
            axis=1
        )
        
        resampled.reset_index(inplace=True)
        
        logger.info(f"Resampled taker flow data from {len(df)} to {len(resampled)} rows")
        return resampled
    
    def align_dataframes(self, dataframes: Dict[str, pd.DataFrame], 
                        on: str = "timestamp") -> Dict[str, pd.DataFrame]:
        """Align multiple DataFrames to common timestamps.
        
        Args:
            dataframes: Dictionary of DataFrames to align
            on: Column to align on
            
        Returns:
            Dictionary of aligned DataFrames
        """
        if not dataframes:
            return {}
        
        # Find common timestamp range
        min_ts = None
        max_ts = None
        
        for name, df in dataframes.items():
            if df.empty:
                continue
            df_ts = pd.to_datetime(df[on])
            if min_ts is None or df_ts.min() > min_ts:
                min_ts = df_ts.min()
            if max_ts is None or df_ts.max() < max_ts:
                max_ts = df_ts.max()
        
        if min_ts is None or max_ts is None:
            logger.warning("No valid data to align")
            return dataframes
        
        # Create common index
        common_index = pd.date_range(start=min_ts, end=max_ts, freq=self.target_freq)
        
        aligned = {}
        for name, df in dataframes.items():
            if df.empty:
                aligned[name] = df
                continue
            
            df = df.copy()
            df[on] = pd.to_datetime(df[on])
            df.set_index(on, inplace=True)
            
            # Reindex to common index
            df_aligned = df.reindex(common_index)
            df_aligned.reset_index(inplace=True)
            df_aligned.rename(columns={"index": on}, inplace=True)
            
            aligned[name] = df_aligned
            
            logger.info(f"Aligned {name}: {len(df)} -> {len(df_aligned)} rows")
        
        return aligned
    
    def fill_gaps(self, df: pd.DataFrame, method: str = "ffill", 
                  max_gap_hours: int = 6) -> pd.DataFrame:
        """Fill gaps in time series data.
        
        Args:
            df: DataFrame with timestamp column
            method: Fill method (ffill, bfill, interpolate)
            max_gap_hours: Maximum gap size to fill
            
        Returns:
            DataFrame with gaps filled
        """
        if df.empty:
            return df
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Create complete time index
        full_index = pd.date_range(
            start=df.index.min(), 
            end=df.index.max(), 
            freq=self.target_freq
        )
        
        # Reindex
        df_full = df.reindex(full_index)
        
        # Calculate gap sizes
        gap_mask = df_full.isna().any(axis=1)
        
        # Only fill gaps smaller than max_gap_hours
        if method == "ffill":
            df_filled = df_full.fillna(method="ffill", limit=max_gap_hours)
        elif method == "bfill":
            df_filled = df_full.fillna(method="bfill", limit=max_gap_hours)
        elif method == "interpolate":
            df_filled = df_full.interpolate(method="time", limit=max_gap_hours)
        else:
            df_filled = df_full
        
        df_filled.reset_index(inplace=True)
        df_filled.rename(columns={"index": "timestamp"}, inplace=True)
        
        filled_count = gap_mask.sum() - df_filled.isna().any(axis=1).sum()
        logger.info(f"Filled {filled_count} gaps in data")
        
        return df_filled


def resample_to_hourly(df: pd.DataFrame, data_type: str) -> pd.DataFrame:
    """Convenience function to resample data to hourly.
    
    Args:
        df: DataFrame to resample
        data_type: Type of data (price, funding, oi, liquidation, long_short, taker_flow)
        
    Returns:
        Resampled DataFrame
    """
    resampler = DataResampler("1h")
    
    resample_methods = {
        "price": resampler.resample_price_data,
        "funding": resampler.resample_funding_data,
        "oi": resampler.resample_oi_data,
        "liquidation": resampler.resample_liquidation_data,
        "long_short": resampler.resample_long_short_data,
        "taker_flow": resampler.resample_taker_flow_data
    }
    
    if data_type not in resample_methods:
        logger.warning(f"Unknown data type: {data_type}, returning as-is")
        return df
    
    return resample_methods[data_type](df)