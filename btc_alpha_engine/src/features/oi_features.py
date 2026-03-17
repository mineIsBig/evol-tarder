import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


def generate_oi_features(oi_df: pd.DataFrame, price_df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Generate open interest-based features."""
    if oi_df.empty:
        return oi_df
        
    try:
        # Ensure data is sorted by timestamp
        oi_df = oi_df.sort_values('timestamp').reset_index(drop=True)
        
        # OI level features
        oi_df[f'{symbol}_oi_level'] = oi_df['open_interest']
        oi_df[f'{symbol}_oi_zscore_24h'] = (
            oi_df['open_interest'] - oi_df['open_interest'].rolling(24).mean()
        ) / oi_df['open_interest'].rolling(24).std()
        
        oi_df[f'{symbol}_oi_zscore_7d'] = (
            oi_df['open_interest'] - oi_df['open_interest'].rolling(168).mean()
        ) / oi_df['open_interest'].rolling(168).std()
        
        # OI change features
        oi_df[f'{symbol}_oi_change_1h'] = oi_df['open_interest'].pct_change(1)
        oi_df[f'{symbol}_oi_change_4h'] = oi_df['open_interest'].pct_change(4)
        oi_df[f'{symbol}_oi_change_24h'] = oi_df['open_interest'].pct_change(24)
        
        # OI acceleration
        oi_df[f'{symbol}_oi_acceleration_4h'] = oi_df[f'{symbol}_oi_change_1h'].diff(4)
        oi_df[f'{symbol}_oi_acceleration_12h'] = oi_df[f'{symbol}_oi_change_1h'].diff(12)
        
        # OI divergence vs price (if price data available)
        if not price_df.empty:
            # Merge on timestamp
            merged = pd.merge(oi_df, price_df[['timestamp', 'close']], on='timestamp', how='left')
            
            # Calculate price change
            merged['price_change_4h'] = merged['close'].pct_change(4)
            
            # OI divergence: OI change vs price change
            merged[f'{symbol}_oi_price_divergence_4h'] = (
                merged[f'{symbol}_oi_change_4h'] - merged['price_change_4h']
            )
            
            # OI trend vs price trend
            merged[f'{symbol}_oi_price_trend_diff'] = (
                np.sign(merged[f'{symbol}_oi_change_4h']) - np.sign(merged['price_change_4h'])
            )
            
            # Copy features back to oi_df
            oi_df[f'{symbol}_oi_price_divergence_4h'] = merged[f'{symbol}_oi_price_divergence_4h']
            oi_df[f'{symbol}_oi_price_trend_diff'] = merged[f'{symbol}_oi_price_trend_diff']
        
        # OI concentration (if account data available)
        if 'long_accounts' in oi_df.columns and 'short_accounts' in oi_df.columns:
            oi_df[f'{symbol}_oi_per_long_account'] = oi_df['open_interest'] / oi_df['long_accounts']
            oi_df[f'{symbol}_oi_per_short_account'] = oi_df['open_interest'] / oi_df['short_accounts']
            oi_df[f'{symbol}_oi_concentration_ratio'] = (
                oi_df[f'{symbol}_oi_per_long_account'] / oi_df[f'{symbol}_oi_per_short_account']
            )
        
        logger.info(f"Generated OI features for {symbol}: {len(oi_df)} records")
        return oi_df
        
    except Exception as e:
        logger.error(f"Error generating OI features for {symbol}: {e}")
        return oi_df
