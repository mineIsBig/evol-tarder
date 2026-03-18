import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class Resampler:
    """Resample and align data to hourly UTC timestamps."""
    
    def __init__(self):
        self.utc_hour = timedelta(hours=1)
    
    def resample_price_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample price data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in price data")
            return pd.DataFrame()
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Resample to hourly UTC
        resampled = df.resample('1H').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum',
        })
        
        # Drop rows with NaN in OHLC
        resampled = resampled.dropna(subset=['open', 'high', 'low', 'close'])
        
        return resampled.reset_index()
    
    def resample_funding_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample funding data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in funding data")
            return pd.DataFrame()
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For funding rates, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_oi_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample open interest data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in OI data")
            return pd.DataFrame()
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For OI, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_liquidation_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample liquidation data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in liquidation data")
            return pd.DataFrame()
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For liquidations, we sum the quantities and USD values
        numeric_columns = [col for col in df.columns if df[col].dtype in ['int64', 'float64']]
        agg_dict = {col: 'sum' for col in numeric_columns}
        resampled = df.resample('1H').agg(agg_dict)
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_long_short_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample long/short ratio data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in long/short data")
            return pd.DataFrame()
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For ratios, we take the last value in the hour
        resampled = df.resample('1H').last()
        resampled = resampled.dropna()
        
        return resampled.reset_index()
    
    def resample_taker_flow_data(self, data: List[Dict]) -> pd.DataFrame:
        """Resample taker flow data to hourly UTC."""
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        if 'timestamp' not in df.columns:
            logger.warning("No timestamp column in taker flow data")
            return pd.DataFrame()
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # For flow data, we sum the volumes
        numeric_columns = [col for col in df.columns if df[col].dtype in ['int64', 'float64']]
        agg_dict = {col: 'sum' for col in numeric_columns}
        resampled = df.resample('1H').agg(agg_dict)
        resampled = resampled.dropna()
        
        return resampled.reset_index()
