# src/features/flow_features.py
"""Taker flow feature engineering for BTC Alpha Engine."""
from typing import List, Optional
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FlowFeatureEngineer:
    """Engineer taker buy/sell flow-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]
    
    def calculate_flow_ratios(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate taker flow ratio features."""
        df = df.copy()
        
        # Fill missing values
        df['taker_buy_volume'] = df['taker_buy_volume'].fillna(0)
        df['taker_sell_volume'] = df['taker_sell_volume'].fillna(0)
        
        # Total volume
        df['total_taker_volume'] = df['taker_buy_volume'] + df['taker_sell_volume']
        
        # Buy/sell ratio
        df['buy_sell_ratio'] = np.where(
            df['taker_sell_volume'] > 0,
            df['taker_buy_volume'] / df['taker_sell_volume'],
            np.where(df['taker_buy_volume'] > 0, np.inf, 1)
        )
        
        # Buy volume percentage
        df['buy_volume_pct'] = np.where(
            df['total_taker_volume'] > 0,
            df['taker_buy_volume'] / df['total_taker_volume'],
            0.5
        )
        
        # Sell volume percentage
        df['sell_volume_pct'] = 1 - df['buy_volume_pct']
        
        # Net flow (buy - sell)
        df['net_flow_volume'] = df['taker_buy_volume'] - df['taker_sell_volume']
        df['net_flow_pct'] = np.where(
            df['total_taker_volume'] > 0,
            df['net_flow_volume'] / df['total_taker_volume'],
            0
        )
        
        return df
    
    def calculate_flow_changes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate taker flow change features."""
        df = df.copy()
        
        # Flow changes
        for period in [1, 4, 8, 12]:
            df[f'net_flow_change_{period}h'] = df['net_flow_volume'].diff(period)
            df[f'buy_sell_ratio_change_{period}h'] = df['buy_sell_ratio'].diff(period)
        
        # Flow momentum
        for window in [6, 12, 24]:
            df[f'net_flow_momentum_{window}h'] = (
                df['net_flow_volume'].rolling(window=window).mean()
            )
            df[f'buy_sell_ratio_ma_{window}h'] = (
                df['buy_sell_ratio'].rolling(window=window).mean()
            )
        
        return df
    
    def calculate_flow_divergence(self, df: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate flow-price divergence features."""
        df = df.copy()
        
        if price_df is not None and not price_df.empty:
            df = df.join(price_df[['close']], how='left')
            
            # Price change
            df['price_return_24h'] = df['close'].pct_change(24)
            
            # Flow divergence: price up but sell flow dominant (bearish divergence)
            df['flow_price_divergence_bearish'] = (
                (df['price_return_24h'] > 0.02) & (df['net_flow_pct'] < -0.1)
            ).astype(int)
            
            # Flow divergence: price down but buy flow dominant (bullish divergence)
            df['flow_price_divergence_bullish'] = (
                (df['price_return_24h'] < -0.02) & (df['net_flow_pct'] > 0.1)
            ).astype(int)
            
            # Correlation between flow and price
            for window in [24, 48]:
                df[f'flow_price_corr_{window}h'] = (
                    df['net_flow_pct'].rolling(window=window).corr(df['price_return_24h'])
                )
        
        return df
    
    def calculate_flow_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate flow regime features."""
        df = df.copy()
        
        for window in [24, 48]:
            # Flow percentiles
            p10 = df['net_flow_pct'].rolling(window=window).quantile(0.10)
            p25 = df['net_flow_pct'].rolling(window=window).quantile(0.25)
            p75 = df['net_flow_pct'].rolling(window=window).quantile(0.75)
            p90 = df['net_flow_pct'].rolling(window=window).quantile(0.90)
            
            # Flow regime
            conditions = [
                df['net_flow_pct'] > p90,
                df['net_flow_pct'] > p75,
                df['net_flow_pct'] < p10,
                df['net_flow_pct'] < p25
            ]
            choices = [3, 2, -3, -2]  # Strong buy, buy, strong sell, sell
            df[f'flow_regime_{window}h'] = np.select(conditions, choices, default=0)
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame, price_df: pd.DataFrame = None) -> pd.DataFrame:
        """Calculate all flow features."""
        df = df.copy()
        
        df = self.calculate_flow_ratios(df)
        df = self.calculate_flow_changes(df)
        df = self.calculate_flow_regime(df)
        
        if price_df is not None:
            df = self.calculate_flow_divergence(df, price_df)
        
        return df