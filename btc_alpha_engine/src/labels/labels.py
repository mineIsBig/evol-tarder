"""Label generation for BTC Alpha Engine.

This module generates labels for training machine learning models,
including forward returns, ternary labels, and triple-barrier labels.
"""
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class LabelGenerator:
    """Generate labels for model training."""
    
    def __init__(self):
        self.horizons = [1, 4, 8, 12, 24]
    
    def calculate_forward_returns(self, df: pd.DataFrame, 
                                   price_col: str = "close") -> pd.DataFrame:
        """Calculate forward returns for multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with forward return columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"forward_return_{h}h"] = df[price_col].shift(-h) / df[price_col] - 1
        
        return df
    
    def calculate_ternary_labels(self, df: pd.DataFrame,
                                  price_col: str = "close",
                                  threshold: float = 0.001) -> pd.DataFrame:
        """Calculate ternary labels (-1, 0, 1) for multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            threshold: Minimum return threshold for non-zero label
            
        Returns:
            DataFrame with ternary label columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            forward_return = df[price_col].shift(-h) / df[price_col] - 1
            
            # Ternary classification
            df[f"ternary_label_{h}h"] = 0  # Neutral
            df.loc[forward_return > threshold, f"ternary_label_{h}h"] = 1  # Long
            df.loc[forward_return < -threshold, f"ternary_label_{h}h"] = -1  # Short
        
        return df
    
    def calculate_mfe_mae(self, df: pd.DataFrame,
                          price_col: str = "close",
                          high_col: str = "high",
                          low_col: str = "low") -> pd.DataFrame:
        """Calculate Maximum Favorable Excursion (MFE) and 
        Maximum Adverse Excursion (MAE) for multiple horizons.
        
        Args:
            df: DataFrame with OHLC data
            price_col: Column name for close price
            high_col: Column name for high price
            low_col: Column name for low price
            
        Returns:
            DataFrame with MFE/MAE columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            # Forward-looking window
            future_highs = df[high_col].rolling(window=h, min_periods=1).max().shift(-h)
            future_lows = df[low_col].rolling(window=h, min_periods=1).min().shift(-h)
            
            # MFE and MAE as percentages
            df[f"mfe_{h}h"] = (future_highs / df[price_col] - 1)
            df[f"mae_{h}h"] = (future_lows / df[price_col] - 1)
            
            # Alternative: MFE/MAE ratio
            df[f"mfe_mae_ratio_{h}h"] = df[f"mfe_{h}h"] / (df[f"mae_{h}h"].abs() + 1e-10)
        
        return df
    
    def calculate_triple_barrier_labels(self, df: pd.DataFrame,
                                        price_col: str = "close",
                                        profit_taking: float = 0.02,
                                        stop_loss: float = 0.01,
                                        max_holding: int = 24) -> pd.DataFrame:
        """Calculate triple-barrier labels.
        
        The triple barrier method labels each point based on which barrier
        is hit first: profit taking, stop loss, or time barrier.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            profit_taking: Profit taking threshold
            stop_loss: Stop loss threshold
            max_holding: Maximum holding period
            
        Returns:
            DataFrame with triple barrier label columns
        """
        df = df.copy()
        
        labels = []
        returns = []
        holding_periods = []
        
        for i in range(len(df) - max_holding):
            entry_price = df[price_col].iloc[i]
            
            # Calculate barriers
            upper_barrier = entry_price * (1 + profit_taking)
            lower_barrier = entry_price * (1 - stop_loss)
            
            # Look forward
            future_prices = df[price_col].iloc[i+1:i+max_holding+1]
            
            # Find first touch
            label = 0
            ret = 0
            holding = max_holding
            
            for j, price in enumerate(future_prices):
                if price >= upper_barrier:
                    label = 1
                    ret = profit_taking
                    holding = j + 1
                    break
                elif price <= lower_barrier:
                    label = -1
                    ret = -stop_loss
                    holding = j + 1
                    break
            else:
                # Time barrier hit
                final_price = future_prices.iloc[-1]
                ret = final_price / entry_price - 1
                label = 1 if ret > 0 else (-1 if ret < 0 else 0)
                holding = max_holding
            
            labels.append(label)
            returns.append(ret)
            holding_periods.append(holding)
        
        # Pad with NaN for the last max_holding rows
        labels.extend([np.nan] * max_holding)
        returns.extend([np.nan] * max_holding)
        holding_periods.extend([np.nan] * max_holding)
        
        df["triple_barrier_label"] = labels
        df["triple_barrier_return"] = returns
        df["triple_barrier_holding"] = holding_periods
        
        return df
    
    def calculate_meta_labels(self, df: pd.DataFrame,
                              primary_model_predictions: pd.Series,
                              price_col: str = "close") -> pd.DataFrame:
        """Calculate meta-labels for secondary model.
        
        Meta-labels indicate whether the primary model's prediction
        was correct or not.
        
        Args:
            df: DataFrame with price data
            primary_model_predictions: Predictions from primary model
            price_col: Column name for price
            
        Returns:
            DataFrame with meta-label columns
        """
        df = df.copy()
        
        for h in self.horizons:
            forward_return = df[price_col].shift(-h) / df[price_col] - 1
            
            # Primary model was correct if:
            # - Predicted long and forward return > 0
            # - Predicted short and forward return < 0
            # - Predicted neutral and |forward return| < threshold
            threshold = 0.001
            
            correct = (
                ((primary_model_predictions == 1) & (forward_return > threshold)) |
                ((primary_model_predictions == -1) & (forward_return < -threshold)) |
                ((primary_model_predictions == 0) & (forward_return.abs() <= threshold))
            )
            
            df[f"meta_label_{h}h"] = correct.astype(int)
        
        return df
    
    def generate_all_labels(self, df: pd.DataFrame,
                            price_col: str = "close",
                            high_col: str = "high",
                            low_col: str = "low") -> pd.DataFrame:
        """Generate all label types.
        
        Args:
            df: DataFrame with OHLC data
            price_col: Column name for close price
            high_col: Column name for high price
            low_col: Column name for low price
            
        Returns:
            DataFrame with all labels
        """
        logger.info("Generating labels...")
        
        df = self.calculate_forward_returns(df, price_col)
        df = self.calculate_ternary_labels(df, price_col)
        
        if high_col in df.columns and low_col in df.columns:
            df = self.calculate_mfe_mae(df, price_col, high_col, low_col)
        
        logger.info(f"Generated labels for horizons: {self.horizons}")
        
        return df
    
    def get_label_columns(self) -> List[str]:
        """Get list of label column names.
        
        Returns:
            List of label column names
        """
        columns = []
        
        for h in self.horizons:
            columns.extend([
                f"forward_return_{h}h",
                f"ternary_label_{h}h",
                f"mfe_{h}h",
                f"mae_{h}h",
                f"mfe_mae_ratio_{h}h"
            ])
        
        return columns


def generate_labels(df: pd.DataFrame,
                    price_col: str = "close",
                    high_col: str = "high",
                    low_col: str = "low") -> pd.DataFrame:
    """Convenience function to generate all labels.
    
    Args:
        df: DataFrame with OHLC data
        price_col: Column name for close price
        high_col: Column name for high price
        low_col: Column name for low price
        
    Returns:
        DataFrame with all labels
    """
    generator = LabelGenerator()
    return generator.generate_all_labels(df, price_col, high_col, low_col)