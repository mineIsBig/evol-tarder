"""Data resampling utilities for aligning to hourly UTC."""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def resample_price_data(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Resample price data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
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
            'trades': 'sum'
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
        
        # For liquidations, we sum the quantities and USD values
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
        
        # For flow data, we sum the volumes and calculate ratio
        resampled = df.resample('1H').agg({
            'buy_volume': 'sum',
            'sell_volume': 'sum'
        })
        
        # Calculate buy/sell ratio
        total_volume = resampled['buy_volume'] + resampled['sell_volume']
        resampled['buy_sell_ratio'] = resampled['buy_volume'] / total_volume.where(total_volume > 0, 1)
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def align_all_data(
        self,
        price_data: List[Dict[str, Any]],
        funding_data: List[Dict[str, Any]],
        oi_data: List[Dict[str, Any]],
        liquidation_data: List[Dict[str, Any]],
        long_short_data: List[Dict[str, Any]],
        taker_flow_data: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """Align all data sources to hourly UTC timestamps and merge into single DataFrame."""
        logger.info("Aligning all data sources to hourly UTC")
        
        # Resample each data source
        price_df = self.resample_price_data(price_data)
        funding_df = self.resample_funding_data(funding_data)
        oi_df = self.resample_oi_data(oi_data)
        liquidation_df = self.resample_liquidation_data(liquidation_data)
        long_short_df = self.resample_long_short_data(long_short_data)
        taker_flow_df = self.resample_taker_flow_data(taker_flow_data)
        
        # Start with price data as base
        if price_df.empty:
            logger.warning("No price data available for alignment")
            return pd.DataFrame()
        
        merged = price_df.copy()
        
        # Merge funding data
        if not funding_df.empty:
            merged = merged.merge(
                funding_df[['timestamp', 'funding_rate', 'mark_price', 'index_price', 'open_interest']],
                on='timestamp',
                how='left'
            )
        
        # Merge OI data
        if not oi_df.empty:
            merged = merged.merge(
                oi_df[['timestamp', 'open_interest', 'volume', 'price']],
                on='timestamp',
                how='left',
                suffixes=('', '_oi')
            )
        
        # Merge liquidation data
        if not liquidation_df.empty:
            merged = merged.merge(
                liquidation_df[['timestamp', 'quantity', 'price', 'total_liquidation_usd']],
                on='timestamp',
                how='left',
                suffixes=('', '_liq')
            )
        
        # Merge long/short data
        if not long_short_df.empty:
            merged = merged.merge(
                long_short_df[['timestamp', 'long_short_ratio', 'long_account_pct', 
                              'short_account_pct', 'long_position_pct', 'short_position_pct']],
                on='timestamp',
                how='left'
            )
        
        # Merge taker flow data
        if not taker_flow_df.empty:
            merged = merged.merge(
                taker_flow_df[['timestamp', 'buy_volume', 'sell_volume', 'buy_sell_ratio']],
                on='timestamp',
                how='left'
            )
        
        logger.info(f"Aligned data: {len(merged)} rows from {merged['timestamp'].min()} to {merged['timestamp'].max()}")
        
        return merged
