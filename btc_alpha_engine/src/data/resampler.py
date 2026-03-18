"""Data resampling utilities for BTC Alpha Engine."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

import pandas as pd
import numpy as np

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
        records = []
        for item in data:
            records.append({
                'timestamp': item.timestamp,
                'open': item.open,
                'high': item.high,
                'low': item.low,
                'close': item.close,
                'volume': item.volume,
                'quote_volume': item.quote_volume,
                'trades': item.trades,
            })
        
        df = pd.DataFrame(records)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Resample to hourly UTC
        resampled = df.resample('1H').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
            'quote_volume': 'sum',
            'trades': 'sum',
        })
        
        # Drop rows with NaN in OHLC
        resampled = resampled.dropna(subset=['open', 'high', 'low', 'close'])
        
        return resampled.reset_index()
    
    def resample_funding_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample funding data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For funding rates, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_oi_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample open interest data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For OI, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_liquidation_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample liquidation data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For liquidations, we sum the quantities
        resampled = df.resample('1H').agg({
            'quantity': 'sum',
            'price': 'mean'  # Average price of liquidations
        })
        
        # Calculate total liquidation USD
        resampled['total_liquidation_usd'] = resampled['quantity'] * resampled['price']
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_long_short_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample long/short ratio data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For ratios, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_taker_flow_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample taker flow data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For flow data, we sum the volumes
        resampled = df.resample('1H').agg({
            'buy_volume': 'sum',
            'sell_volume': 'sum'
        })
        
        # Calculate buy/sell ratio
        total_volume = resampled['buy_volume'] + resampled['sell_volume']
        resampled['buy_sell_ratio'] = resampled['buy_volume'] / total_volume.where(total_volume > 0, 1)
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def align_dataframes(
        self,
        price_df: pd.DataFrame,
        funding_df: pd.DataFrame,
        oi_df: pd.DataFrame,
        liquidation_df: pd.DataFrame,
        long_short_df: pd.DataFrame,
        taker_flow_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Align all dataframes to common timestamps."""
        # Start with price data as the base
        result = price_df.copy()
        
        # Merge funding data
        if not funding_df.empty:
            result = result.merge(
                funding_df, on='timestamp', how='left', suffixes=('', '_funding')
            )
        
        # Merge OI data
        if not oi_df.empty:
            result = result.merge(
                oi_df, on='timestamp', how='left', suffixes=('', '_oi')
            )
        
        # Merge liquidation data
        if not liquidation_df.empty:
            result = result.merge(
                liquidation_df, on='timestamp', how='left', suffixes=('', '_liq')
            )
        
        # Merge long/short data
        if not long_short_df.empty:
            result = result.merge(
                long_short_df, on='timestamp', how='left', suffixes=('', '_ls')
            )
        
        # Merge taker flow data
        if not taker_flow_df.empty:
            result = result.merge(
                taker_flow_df, on='timestamp', how='left', suffixes=('', '_flow')
            )
        
        # Forward fill missing values for non-price data
        cols_to_ffill = [col for col in result.columns if col not in [
            'timestamp', 'open', 'high', 'low', 'close', 'volume', 'quote_volume', 'trades'
        ]]
        result[cols_to_ffill] = result[cols_to_ffill].fillna(method='ffill')
        
        return result
