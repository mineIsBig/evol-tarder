"""Data resampling utilities for aligning to hourly UTC."""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
import numpy as np

from src.common.logging import get_logger


logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def align_to_hourly(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> pd.DataFrame:
        """Align timestamps to hourly boundaries."""
        if df.empty:
            return df
        
        df = df.copy()
        
        # Ensure timestamp column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Floor to hour
        df[timestamp_col] = df[timestamp_col].dt.floor("H")
        
        return df
    
    def resample_price_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample price data to hourly UTC."""
        if df.empty:
            return df
        
        # Align timestamps
        df = self.align_to_hourly(df)
        
        # Group by timestamp and aggregate
        agg_dict = {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }
        
        # Add optional columns if present
        for col in ["quote_volume", "trades", "funding_rate", "open_interest"]:
            if col in df.columns:
                if col in ["quote_volume", "trades"]:
                    agg_dict[col] = "sum"
                else:
                    agg_dict[col] = "last"
        
        resampled = df.groupby("timestamp").agg(agg_dict).reset_index()
        
        # Drop rows with NaN in OHLC
        resampled = resampled.dropna(subset=["open", "high", "low", "close"])
        
        return resampled
    
    def resample_funding_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample funding data to hourly UTC."""
        if df.empty:
            return df
        
        df = self.align_to_hourly(df)
        
        # For funding rates, take the last value in the hour
        agg_dict = {
            "funding_rate": "last",
            "mark_price": "last",
            "index_price": "last",
            "open_interest": "last",
        }
        
        resampled = df.groupby("timestamp").agg(agg_dict).reset_index()
        resampled = resampled.dropna()
        
        return resampled
    
    def resample_oi_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample open interest data to hourly UTC."""
        if df.empty:
            return df
        
        df = self.align_to_hourly(df)
        
        # For OI, take the last value in the hour
        agg_dict = {
            "open_interest": "last",
            "volume": "sum",
            "price": "last",
        }
        
        resampled = df.groupby("timestamp").agg(agg_dict).reset_index()
        resampled = resampled.dropna()
        
        return resampled
    
    def resample_liquidation_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample liquidation data to hourly UTC."""
        if df.empty:
            return df
        
        df = self.align_to_hourly(df)
        
        # For liquidations, sum the quantities and calculate USD values
        df["liquidation_usd"] = df["quantity"] * df["price"]
        
        # Separate long and short liquidations
        long_liq = df[df["side"] == "long"].groupby("timestamp").agg({
            "quantity": "sum",
            "liquidation_usd": "sum",
        }).rename(columns={"quantity": "long_quantity", "liquidation_usd": "long_usd"})
        
        short_liq = df[df["side"] == "short"].groupby("timestamp").agg({
            "quantity": "sum",
            "liquidation_usd": "sum",
        }).rename(columns={"quantity": "short_quantity", "liquidation_usd": "short_usd"})
        
        # Combine
        resampled = pd.concat([long_liq, short_liq], axis=1).fillna(0).reset_index()
        resampled["total_quantity"] = resampled.get("long_quantity", 0) + resampled.get("short_quantity", 0)
        resampled["total_usd"] = resampled.get("long_usd", 0) + resampled.get("short_usd", 0)
        
        return resampled
    
    def resample_long_short_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample long/short ratio data to hourly UTC."""
        if df.empty:
            return df
        
        df = self.align_to_hourly(df)
        
        # For ratios, take the last value in the hour
        agg_dict = {
            "long_short_ratio": "last",
            "long_account_pct": "last",
            "short_account_pct": "last",
            "long_position_pct": "last",
            "short_position_pct": "last",
        }
        
        resampled = df.groupby("timestamp").agg(agg_dict).reset_index()
        resampled = resampled.dropna()
        
        return resampled
    
    def resample_taker_flow_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample taker flow data to hourly UTC."""
        if df.empty:
            return df
        
        df = self.align_to_hourly(df)
        
        # For flow data, sum the volumes
        agg_dict = {
            "buy_volume": "sum",
            "sell_volume": "sum",
        }
        
        resampled = df.groupby("timestamp").agg(agg_dict).reset_index()
        
        # Calculate buy/sell ratio
        total_volume = resampled["buy_volume"] + resampled["sell_volume"]
        resampled["buy_sell_ratio"] = resampled["buy_volume"] / total_volume.where(total_volume > 0, 1)
        
        return resampled
    
    def merge_data_sources(
        self,
        price_df: pd.DataFrame,
        funding_df: Optional[pd.DataFrame] = None,
        oi_df: Optional[pd.DataFrame] = None,
        liq_df: Optional[pd.DataFrame] = None,
        ls_df: Optional[pd.DataFrame] = None,
        flow_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """Merge all data sources on timestamp."""
        if price_df.empty:
            logger.warning("Price data is empty, cannot merge")
            return price_df
        
        merged = price_df.copy()
        
        data_sources = [
            (funding_df, "funding_"),
            (oi_df, "oi_"),
            (liq_df, "liq_"),
            (ls_df, "ls_"),
            (flow_df, "flow_"),
        ]
        
        for df, prefix in data_sources:
            if df is not None and not df.empty:
                # Add prefix to avoid column name collisions
                df_prefixed = df.copy()
                cols_to_rename = [c for c in df.columns if c != "timestamp"]
                df_prefixed = df_prefixed.rename(columns={c: f"{prefix}{c}" for c in cols_to_rename})
                
                merged = merged.merge(df_prefixed, on="timestamp", how="left")
        
        return merged
