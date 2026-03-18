"""Data resampling utilities for aligning to hourly UTC."""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def _floor_to_hour(self, dt: datetime) -> datetime:
        """Floor datetime to the hour."""
        return dt.replace(minute=0, second=0, microsecond=0)
    
    def resample_price_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample price data to hourly UTC.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty price data for resampling")
            return pd.DataFrame()
        
        # Ensure timestamp is datetime
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Resample to hourly
        resampled = df.resample("1H").agg({
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        })
        
        # Drop rows with NaN in OHLC
        resampled = resampled.dropna(subset=["open", "high", "low", "close"])
        
        logger.info("Resampled price data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def resample_funding_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample funding data to hourly UTC.
        
        Args:
            df: DataFrame with funding data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty funding data for resampling")
            return pd.DataFrame()
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For funding rates, take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        logger.info("Resampled funding data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def resample_oi_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample open interest data to hourly UTC.
        
        Args:
            df: DataFrame with OI data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty OI data for resampling")
            return pd.DataFrame()
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For OI, take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        logger.info("Resampled OI data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def resample_liquidation_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample liquidation data to hourly UTC.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty liquidation data for resampling")
            return pd.DataFrame()
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For liquidations, sum the quantities
        resampled = df.resample("1H").agg({
            "quantity": "sum",
            "price": "mean",
        })
        
        # Calculate total liquidation USD
        resampled["total_liquidation_usd"] = resampled["quantity"] * resampled["price"]
        resampled = resampled.dropna()
        
        logger.info("Resampled liquidation data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def resample_long_short_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample long/short ratio data to hourly UTC.
        
        Args:
            df: DataFrame with long/short data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty long/short data for resampling")
            return pd.DataFrame()
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For ratios, take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        logger.info("Resampled long/short data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def resample_taker_flow_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Resample taker flow data to hourly UTC.
        
        Args:
            df: DataFrame with taker flow data
            
        Returns:
            Resampled DataFrame
        """
        if df.empty:
            logger.warning("Empty taker flow data for resampling")
            return pd.DataFrame()
        
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For flow data, sum the volumes
        resampled = df.resample("1H").agg({
            "buy_volume": "sum",
            "sell_volume": "sum",
        })
        
        # Calculate buy/sell ratio
        total_volume = resampled["buy_volume"] + resampled["sell_volume"]
        resampled["buy_sell_ratio"] = resampled["buy_volume"] / total_volume.where(total_volume > 0, 1)
        resampled = resampled.dropna()
        
        logger.info("Resampled taker flow data", original_rows=len(df), resampled_rows=len(resampled))
        
        return resampled.reset_index()
    
    def align_dataframes(
        self,
        price_df: pd.DataFrame,
        funding_df: Optional[pd.DataFrame] = None,
        oi_df: Optional[pd.DataFrame] = None,
        liquidation_df: Optional[pd.DataFrame] = None,
        long_short_df: Optional[pd.DataFrame] = None,
        taker_flow_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """Align multiple dataframes to common hourly timestamps.
        
        Args:
            price_df: Price data DataFrame
            funding_df: Optional funding data
            oi_df: Optional OI data
            liquidation_df: Optional liquidation data
            long_short_df: Optional long/short data
            taker_flow_df: Optional taker flow data
            
        Returns:
            Merged DataFrame with all data aligned
        """
        if price_df.empty:
            logger.error("Price data is required for alignment")
            return pd.DataFrame()
        
        # Start with price data
        aligned = price_df.copy()
        aligned["timestamp"] = pd.to_datetime(aligned["timestamp"])
        
        # Merge each data source
        dataframes = [
            ("funding", funding_df),
            ("oi", oi_df),
            ("liquidation", liquidation_df),
            ("long_short", long_short_df),
            ("taker_flow", taker_flow_df),
        ]
        
        for prefix, df in dataframes:
            if df is not None and not df.empty:
                df = df.copy()
                df["timestamp"] = pd.to_datetime(df["timestamp"])
                
                # Rename columns with prefix
                rename_cols = {col: f"{prefix}_{col}" for col in df.columns if col != "timestamp"}
                df = df.rename(columns=rename_cols)
                
                # Merge on timestamp
                aligned = aligned.merge(df, on="timestamp", how="left")
        
        logger.info(
            "Aligned dataframes",
            price_rows=len(price_df),
            aligned_rows=len(aligned),
            columns=len(aligned.columns),
        )
        
        return aligned