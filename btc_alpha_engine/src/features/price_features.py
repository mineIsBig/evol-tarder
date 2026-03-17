import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


def generate_price_features(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Generate price-based features from OHLCV data."""
    if df.empty:
        return df
        
    try:
        # Ensure data is sorted by timestamp
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Basic price features
        df[f'{symbol}_return_1h'] = df['close'].pct_change(1)
        df[f'{symbol}_return_4h'] = df['close'].pct_change(4)
        df[f'{symbol}_return_8h'] = df['close'].pct_change(8)
        df[f'{symbol}_return_12h'] = df['close'].pct_change(12)
        df[f'{symbol}_return_24h'] = df['close'].pct_change(24)
        
        # Log returns
        df[f'{symbol}_log_return_1h'] = np.log(df['close'] / df['close'].shift(1))
        
        # Price levels
        df[f'{symbol}_price_vs_sma_24h'] = df['close'] / df['close'].rolling(24).mean() - 1
        df[f'{symbol}_price_vs_sma_7d'] = df['close'] / df['close'].rolling(168).mean() - 1  # 7*24
        
        # Volatility features
        df[f'{symbol}_realized_vol_24h'] = df[f'{symbol}_log_return_1h'].rolling(24).std() * np.sqrt(24)
        df[f'{symbol}_realized_vol_7d'] = df[f'{symbol}_log_return_1h'].rolling(168).std() * np.sqrt(168)
        df[f'{symbol}_vol_ratio_24h_7d'] = df[f'{symbol}_realized_vol_24h'] / df[f'{symbol}_realized_vol_7d']
        
        # High-low features
        df[f'{symbol}_hl_ratio'] = (df['high'] - df['low']) / df['close']
        
        # Price movement features
        df[f'{symbol}_close_vs_middle'] = df['close'] / ((df['high'] + df['low']) / 2) - 1
        
        # RSI
        df[f'{symbol}_rsi_14'] = _calculate_rsi(df['close'], 14)
        
        # Bollinger Bands position
        sma_20 = df['close'].rolling(20).mean()
        std_20 = df['close'].rolling(20).std()
        df[f'{symbol}_bb_position'] = (df['close'] - sma_20) / (2 * std_20)
        
        # Price acceleration
        df[f'{symbol}_price_acceleration_4h'] = df[f'{symbol}_return_1h'].diff(4)
        df[f'{symbol}_price_acceleration_12h'] = df[f'{symbol}_return_1h'].diff(12)
        
        logger.info(f"Generated price features for {symbol}: {len(df)} records")
        return df
        
    except Exception as e:
        logger.error(f"Error generating price features for {symbol}: {e}")
        return df


def _calculate_rsi(prices: pd.Series, window: int = 14) -> pd.Series:
    """Calculate RSI indicator."""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi
