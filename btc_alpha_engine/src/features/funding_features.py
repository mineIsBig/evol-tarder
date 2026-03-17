import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


def generate_funding_features(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Generate funding rate-based features."""
    if df.empty:
        return df
        
    try:
        # Ensure data is sorted by timestamp
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Funding level features
        df[f'{symbol}_funding_rate'] = df['rate']
        df[f'{symbol}_funding_rate_zscore_24h'] = (
            df['rate'] - df['rate'].rolling(24).mean()
        ) / df['rate'].rolling(24).std()
        
        df[f'{symbol}_funding_rate_zscore_7d'] = (
            df['rate'] - df['rate'].rolling(168).mean()
        ) / df['rate'].rolling(168).std()
        
        # Funding change features
        df[f'{symbol}_funding_change_1h'] = df['rate'].diff(1)
        df[f'{symbol}_funding_change_4h'] = df['rate'].diff(4)
        df[f'{symbol}_funding_change_24h'] = df['rate'].diff(24)
        
        # Funding persistence (consecutive same sign)
        df[f'{symbol}_funding_sign'] = np.sign(df['rate'])
        df[f'{symbol}_funding_persistence'] = _calculate_persistence(df[f'{symbol}_funding_sign'])
        
        # Extreme funding flags
        df[f'{symbol}_funding_extreme_high'] = (df['rate'] > df['rate'].quantile(0.95)).astype(int)
        df[f'{symbol}_funding_extreme_low'] = (df['rate'] < df['rate'].quantile(0.05)).astype(int)
        
        # Funding momentum
        df[f'{symbol}_funding_momentum_4h'] = df['rate'].diff(4).rolling(4).mean()
        df[f'{symbol}_funding_momentum_12h'] = df['rate'].diff(12).rolling(12).mean()
        
        # Predicted vs actual funding
        if 'predicted_rate' in df.columns:
            df[f'{symbol}_funding_prediction_error'] = df['rate'] - df['predicted_rate']
            df[f'{symbol}_funding_prediction_accuracy'] = 1 - abs(df[f'{symbol}_funding_prediction_error']) / abs(df['rate'])
        
        logger.info(f"Generated funding features for {symbol}: {len(df)} records")
        return df
        
    except Exception as e:
        logger.error(f"Error generating funding features for {symbol}: {e}")
        return df


def _calculate_persistence(series: pd.Series) -> pd.Series:
    """Calculate persistence (consecutive same sign)."""
    persistence = pd.Series(0, index=series.index)
    current_streak = 0
    
    for i in range(len(series)):
        if i == 0:
            persistence.iloc[i] = 0
        elif series.iloc[i] == series.iloc[i-1]:
            current_streak += 1
            persistence.iloc[i] = current_streak
        else:
            current_streak = 0
            persistence.iloc[i] = current_streak
            
    return persistence
