#!/usr/bin/env python3
"""Price-based feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_returns(prices: pd.Series, periods: List[int] = [1, 4, 8, 12, 24]) -> pd.DataFrame:
    """Calculate returns for multiple horizons."""
    returns = {}
    for period in periods:
        returns[f'return_{period}h'] = prices.pct_change(period)
    
    return pd.DataFrame(returns)


def calculate_realized_volatility(returns: pd.Series, windows: List[int] = [12, 24, 48]) -> pd.DataFrame:
    """Calculate realized volatility for multiple windows."""
    vols = {}
    for window in windows:
        vols[f'vol_{window}h'] = returns.rolling(window).std() * np.sqrt(365 * 24)
    
    return pd.DataFrame(vols)


def calculate_moving_averages(prices: pd.Series, windows: List[int] = [8, 24, 48, 96]) -> pd.DataFrame:
    """Calculate moving averages for multiple windows."""
    mas = {}
    for window in windows:
        mas[f'ma_{window}h'] = prices.rolling(window).mean()
    
    return pd.DataFrame(mas)


def calculate_price_momentum(prices: pd.Series, windows: List[int] = [8, 24, 48]) -> pd.DataFrame:
    """Calculate price momentum features."""
    momentum = {}
    for window in windows:
        momentum[f'momentum_{window}h'] = prices / prices.shift(window) - 1
    
    return pd.DataFrame(momentum)


def calculate_price_zscore(prices: pd.Series, windows: List[int] = [24, 48, 96]) -> pd.DataFrame:
    """Calculate price z-scores."""
    zscores = {}
    for window in windows:
        ma = prices.rolling(window).mean()
        std = prices.rolling(window).std()
        zscores[f'zscore_{window}h'] = (prices - ma) / std
    
    return pd.DataFrame(zscores)


def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
    """Calculate Average True Range."""
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    return tr.rolling(window).mean()


def calculate_bollinger_bands(prices: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    """Calculate Bollinger Bands."""
    ma = prices.rolling(window).mean()
    std = prices.rolling(window).std()
    
    return pd.DataFrame({
        'bb_upper': ma + num_std * std,
        'bb_lower': ma - num_std * std,
        'bb_width': (ma + num_std * std - (ma - num_std * std)) / ma,
        'bb_position': (prices - (ma - num_std * std)) / (2 * num_std * std)
    })


def calculate_rsi(prices: pd.Series, window: int = 14) -> pd.Series:
    """Calculate Relative Strength Index."""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi


def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """Calculate MACD."""
    ema_fast = prices.ewm(span=fast).mean()
    ema_slow = prices.ewm(span=slow).mean()
    macd = ema_fast - ema_slow
    macd_signal = macd.ewm(span=signal).mean()
    macd_histogram = macd - macd_signal
    
    return pd.DataFrame({
        'macd': macd,
        'macd_signal': macd_signal,
        'macd_histogram': macd_histogram
    })


def calculate_price_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate all price-based features."""
    if df.empty:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=df.index)
    
    # Returns
    returns = calculate_returns(df['close'])
    features = pd.concat([features, returns], axis=1)
    
    # Volatility
    vols = calculate_realized_volatility(df['close'].pct_change())
    features = pd.concat([features, vols], axis=1)
    
    # Moving averages
    mas = calculate_moving_averages(df['close'])
    features = pd.concat([features, mas], axis=1)
    
    # Momentum
    momentum = calculate_price_momentum(df['close'])
    features = pd.concat([features, momentum], axis=1)
    
    # Z-scores
    zscores = calculate_price_zscore(df['close'])
    features = pd.concat([features, zscores], axis=1)
    
    # ATR
    features['atr_14'] = calculate_atr(df['high'], df['low'], df['close'])
    
    # Bollinger Bands
    bb = calculate_bollinger_bands(df['close'])
    features = pd.concat([features, bb], axis=1)
    
    # RSI
    features['rsi_14'] = calculate_rsi(df['close'])
    
    # MACD
    macd = calculate_macd(df['close'])
    features = pd.concat([features, macd], axis=1)
    
    # Volume features
    features['volume_ma_24'] = df['volume'].rolling(24).mean()
    features['volume_ratio'] = df['volume'] / features['volume_ma_24']
    
    return features
