"""Data resampling utilities for aligning to hourly UTC."""
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from src.common.logging import get_logger
from src.common.types import MarketData


logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def resample_price_data(self, data: List[MarketData]) -> pd.DataFrame:
        """Resample price data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame([{
            "timestamp": item.timestamp,
            "symbol": item.symbol,
            "open": item.open,
            "high": item.high,
            "low": item.low,
            "close": item.close,
            "volume": item.volume
        } for item in data])
        
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # Resample to hourly UTC
        resampled = df.resample("1H").agg({
            "symbol": "first",
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum"
        })
        
        # Drop rows with NaN in OHLC
        resampled = resampled.dropna(subset=["open", "high", "low", "close"])
        
        return resampled.reset_index()
    
    def resample_funding_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample funding data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For funding rates, we take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_oi_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample open interest data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For OI, we take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_liquidation_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample liquidation data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For liquidations, we sum the quantities and USD values
        resampled = df.resample("1H").agg({
            "quantity": "sum",
            "price": "mean"  # Average price of liquidations
        })
        
        # Calculate total liquidation USD
        resampled["total_liquidation_usd"] = resampled["quantity"] * resampled["price"]
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_long_short_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample long/short ratio data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For ratios, we take the last value in the hour
        resampled = df.resample("1H").last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_taker_flow_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample taker flow data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        
        # For flow data, we sum the volumes and calculate ratio
        resampled = df.resample("1H").agg({
            "buy_volume": "sum",
            "sell_volume": "sum"
        })
        
        # Calculate buy/sell ratio
        total_volume = resampled["buy_volume"] + resampled["sell_volume"]
        resampled["buy_sell_ratio"] = resampled["buy_volume"] / total_volume.where(total_volume > 0, 1)
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def align_to_hourly(self, df: pd.DataFrame, timestamp_col: str = "timestamp") -> pd.DataFrame:
        """Align DataFrame to hourly UTC timestamps."""
        if df.empty:
            return df
        
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df[timestamp_col] = df[timestamp_col].dt.floor("H")
        
        return df
