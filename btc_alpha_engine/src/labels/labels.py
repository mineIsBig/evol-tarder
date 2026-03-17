"""Label generation for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime

from ..common.logging import get_logger


class LabelGenerator:
    """Generate labels for model training."""
    
    def __init__(self, horizons: List[int] = None):
        self.logger = get_logger(__name__)
        self.horizons = horizons or [1, 4, 8, 12, 24]
    
    def generate_forward_returns(
        self, 
        prices: pd.Series, 
        horizons: List[int] = None
    ) -> pd.DataFrame:
        """Generate forward return labels for multiple horizons."""
        horizons = horizons or self.horizons
        labels = pd.DataFrame(index=prices.index)
        
        for h in horizons:
            # Forward return
            labels[f"return_{h}h"] = prices.pct_change(h).shift(-h)
            
        return labels
    
    def generate_ternary_labels(
        self, 
        prices: pd.Series, 
        horizons: List[int] = None,
        threshold: float = 0.001
    ) -> pd.DataFrame:
        """Generate ternary side labels (-1, 0, 1) for multiple horizons."""
        horizons = horizons or self.horizons
        labels = pd.DataFrame(index=prices.index)
        
        for h in horizons:
            returns = prices.pct_change(h).shift(-h)
            
            # Ternary classification
            side = np.where(
                returns > threshold, 1,
                np.where(returns < -threshold, -1, 0)
            )
            
            labels[f"side_{h}h"] = side
            
        return labels
    
    def calculate_mfe_mae(
        self, 
        prices: pd.Series, 
        horizon: int = 24
    ) -> Tuple[pd.Series, pd.Series]:
        """Calculate Maximum Favorable Excursion and Maximum Adverse Excursion."""
        mfe_list = []
        mae_list = []
        
        for i in range(len(prices) - horizon):
            entry_price = prices.iloc[i]
            future_prices = prices.iloc[i+1:i+horizon+1]
            
            if len(future_prices) == 0:
                mfe_list.append(0)
                mae_list.append(0)
                continue
            
            # Calculate returns from entry
            returns = (future_prices - entry_price) / entry_price
            
            # MFE: maximum favorable move
            mfe = returns.max()
            
            # MAE: maximum adverse move
            mae = returns.min()
            
            mfe_list.append(mfe)
            mae_list.append(mae)
        
        # Pad with zeros for the last horizon points
        mfe_list.extend([0] * horizon)
        mae_list.extend([0] * horizon)
        
        mfe_series = pd.Series(mfe_list, index=prices.index)
        mae_series = pd.Series(mae_list, index=prices.index)
        
        return mfe_series, mae_series
    
    def generate_all_labels(
        self, 
        prices: pd.Series,
        horizons: List[int] = None
    ) -> pd.DataFrame:
        """Generate all labels for training."""
        horizons = horizons or self.horizons
        
        # Forward returns
        return_labels = self.generate_forward_returns(prices, horizons)
        
        # Ternary side labels
        side_labels = self.generate_ternary_labels(prices, horizons)
        
        # MFE/MAE (using 24h horizon as default)
        mfe, mae = self.calculate_mfe_mae(prices, 24)
        
        # Combine all labels
        all_labels = pd.concat([return_labels, side_labels], axis=1)
        all_labels["mfe"] = mfe
        all_labels["mae"] = mae
        
        self.logger.info(f"Generated {len(all_labels.columns)} labels for {len(horizons)} horizons")
        
        return all_labels
    
    def apply_triple_barrier(
        self, 
        prices: pd.Series,
        profit_target: float = 0.02,
        stop_loss: float = 0.01,
        max_holding: int = 24
    ) -> pd.DataFrame:
        """Apply triple barrier method for meta-labeling."""
        labels = pd.DataFrame(index=prices.index)
        labels["label"] = 0
        labels["return"] = 0.0
        labels["barrier_type"] = ""
        
        for i in range(len(prices) - max_holding):
            entry_price = prices.iloc[i]
            future_prices = prices.iloc[i+1:i+max_holding+1]
            
            if len(future_prices) == 0:
                continue
            
            # Calculate returns
            returns = (future_prices - entry_price) / entry_price
            
            # Check barriers
            profit_hit = (returns >= profit_target).idxmax() if (returns >= profit_target).any() else None
            loss_hit = (returns <= -stop_loss).idxmax() if (returns <= -stop_loss).any() else None
            
            # Determine which barrier was hit first
            if profit_hit is not None and (loss_hit is None or profit_hit < loss_hit):
                labels.iloc[i, labels.columns.get_loc("label")] = 1
                labels.iloc[i, labels.columns.get_loc("return")] = profit_target
                labels.iloc[i, labels.columns.get_loc("barrier_type")] = "profit"
            elif loss_hit is not None and (profit_hit is None or loss_hit < profit_hit):
                labels.iloc[i, labels.columns.get_loc("label")] = -1
                labels.iloc[i, labels.columns.get_loc("return")] = -stop_loss
                labels.iloc[i, labels.columns.get_loc("barrier_type")] = "loss"
            else:
                # Time barrier hit
                final_return = returns.iloc[-1]
                labels.iloc[i, labels.columns.get_loc("label")] = 1 if final_return > 0 else -1
                labels.iloc[i, labels.columns.get_loc("return")] = final_return
                labels.iloc[i, labels.columns.get_loc("barrier_type")] = "time"
        
        return labels
