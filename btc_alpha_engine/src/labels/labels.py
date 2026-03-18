#!/usr/bin/env python3
"""Label generation for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_forward_returns(prices: pd.Series, horizons: List[int] = [1, 4, 8, 12, 24]) -> pd.DataFrame:
    """Calculate forward returns for multiple horizons."""
    returns = {}
    for horizon in horizons:
        returns[f'forward_return_{horizon}h'] = prices.shift(-horizon) / prices - 1
    
    return pd.DataFrame(returns)


def calculate_ternary_labels(forward_returns: pd.DataFrame, 
                              threshold: float = 0.001) -> pd.DataFrame:
    """Calculate ternary labels (-1, 0, 1) based on forward returns."""
    labels = pd.DataFrame(index=forward_returns.index)
    
    for col in forward_returns.columns:
        horizon = col.split('_')[-1]  # Extract horizon from column name
        label_col = f'label_{horizon}'
        
        labels[label_col] = 0  # Neutral
        labels.loc[forward_returns[col] > threshold, label_col] = 1  # Long
        labels.loc[forward_returns[col] < -threshold, label_col] = -1  # Short
    
    return labels


def calculate_mfe_mae(prices: pd.Series, high: pd.Series, low: pd.Series,
                       horizons: List[int] = [1, 4, 8, 12, 24]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate Maximum Favorable Excursion (MFE) and Maximum Adverse Excursion (MAE)."""
    mfe_dict = {}
    mae_dict = {}
    
    for horizon in horizons:
        mfe_list = []
        mae_list = []
        
        for i in range(len(prices) - horizon):
            entry_price = prices.iloc[i]
            
            # Get future prices
            future_high = high.iloc[i+1:i+horizon+1]
            future_low = low.iloc[i+1:i+horizon+1]
            
            # Calculate MFE and MAE
            if not future_high.empty and not future_low.empty:
                max_price = future_high.max()
                min_price = future_low.min()
                
                mfe = (max_price - entry_price) / entry_price
                mae = (entry_price - min_price) / entry_price
                
                mfe_list.append(mfe)
                mae_list.append(mae)
            else:
                mfe_list.append(np.nan)
                mae_list.append(np.nan)
        
        # Pad with NaN for the last horizon periods
        mfe_list.extend([np.nan] * horizon)
        mae_list.extend([np.nan] * horizon)
        
        mfe_dict[f'mfe_{horizon}h'] = mfe_list
        mae_dict[f'mae_{horizon}h'] = mae_list
    
    return pd.DataFrame(mfe_dict, index=prices.index), pd.DataFrame(mae_dict, index=prices.index)


def calculate_volatility_regime(prices: pd.Series, window: int = 24) -> pd.Series:
    """Calculate volatility regime for dynamic thresholding."""
    returns = prices.pct_change()
    volatility = returns.rolling(window).std()
    
    # Classify into low, medium, high volatility
    vol_median = volatility.median()
    vol_75th = volatility.quantile(0.75)
    
    regime = pd.Series(index=prices.index, data=1)  # Medium
    regime[volatility < vol_median * 0.5] = 0  # Low
    regime[volatility > vol_75th] = 2  # High
    
    return regime


def calculate_meta_labels(prices: pd.Series, forward_returns: pd.DataFrame,
                          mfe: pd.DataFrame, mae: pd.DataFrame,
                          profit_threshold: float = 0.01,
                          loss_threshold: float = 0.005) -> pd.DataFrame:
    """Calculate meta-labels using triple barrier method."""
    meta_labels = pd.DataFrame(index=prices.index)
    
    for col in forward_returns.columns:
        horizon = col.split('_')[-1]
        mfe_col = f'mfe_{horizon}'
        mae_col = f'mae_{horizon}'
        
        if mfe_col in mfe.columns and mae_col in mae.columns:
            label_col = f'meta_label_{horizon}'
            
            # Label based on which barrier was hit first
            profit_hit = mfe[mfe_col] >= profit_threshold
            loss_hit = mae[mae_col] >= loss_threshold
            
            meta_labels[label_col] = 0  # Neutral
            meta_labels.loc[profit_hit & ~loss_hit, label_col] = 1  # Profit
            meta_labels.loc[~profit_hit & loss_hit, label_col] = -1  # Loss
            meta_labels.loc[profit_hit & loss_hit, label_col] = 0  # Ambiguous
    
    return meta_labels


def generate_labels(price_df: pd.DataFrame, 
                   horizons: List[int] = [1, 4, 8, 12, 24],
                   ternary_threshold: float = 0.001,
                   calculate_mfe_mae_flag: bool = True,
                   calculate_meta_flag: bool = False) -> pd.DataFrame:
    """Generate all labels for training."""
    logger.info(f"Generating labels for horizons: {horizons}")
    
    prices = price_df['close']
    
    # Forward returns
    forward_returns = calculate_forward_returns(prices, horizons)
    
    # Ternary labels
    ternary_labels = calculate_ternary_labels(forward_returns, ternary_threshold)
    
    labels_df = pd.concat([forward_returns, ternary_labels], axis=1)
    
    # MFE/MAE
    if calculate_mfe_mae_flag:
        logger.info("Calculating MFE/MAE")
        mfe, mae = calculate_mfe_mae(prices, price_df['high'], price_df['low'], horizons)
        labels_df = pd.concat([labels_df, mfe, mae], axis=1)
    
    # Meta labels
    if calculate_meta_flag and calculate_mfe_mae_flag:
        logger.info("Calculating meta labels")
        meta_labels = calculate_meta_labels(prices, forward_returns, mfe, mae)
        labels_df = pd.concat([labels_df, meta_labels], axis=1)
    
    # Drop rows with NaN labels
    labels_df = labels_df.dropna()
    
    logger.info(f"Labels generated. Shape: {labels_df.shape}")
    
    return labels_df


def get_label_distribution(labels_df: pd.DataFrame, horizon: int = 24) -> Dict[str, int]:
    """Get distribution of labels for a specific horizon."""
    label_col = f'label_{horizon}h'
    
    if label_col not in labels_df.columns:
        return {}
    
    distribution = labels_df[label_col].value_counts().to_dict()
    
    return {
        'short': distribution.get(-1, 0),
        'neutral': distribution.get(0, 0),
        'long': distribution.get(1, 0)
    }
