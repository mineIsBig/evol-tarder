"""Purged walk-forward validation for BTC Alpha Engine.

Implements strict walk-forward validation with purging and embargo periods
to prevent data leakage.
"""
from typing import List, Tuple, Optional, Iterator
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from src.common.config import load_walk_forward_config
from src.common.logging import get_logger

logger = get_logger(__name__)


class PurgedWalkForward:
    """Purged walk-forward validation with embargo periods."""
    
    def __init__(self,
                 train_window: int = 720,  # 30 days in hours
                 test_window: int = 168,   # 7 days in hours
                 purge_period: int = 24,   # 1 day in hours
                 embargo_period: int = 12, # 12 hours
                 step_size: int = 24):    # 1 day in hours
        self.train_window = train_window
        self.test_window = test_window
        self.purge_period = purge_period
        self.embargo_period = embargo_period
        self.step_size = step_size
    
    @classmethod
    def from_config(cls) -> "PurgedWalkForward":
        """Create from configuration file."""
        config = load_walk_forward_config()
        return cls(
            train_window=config["train_window"],
            test_window=config["test_window"],
            purge_period=config["purge_period"],
            embargo_period=config["embargo_period"],
            step_size=config["step_size"]
        )
    
    def generate_splits(self, df: pd.DataFrame) -> Iterator[Tuple[pd.DataFrame, pd.DataFrame, int]]:
        """Generate train/test splits with purging and embargo.
        
        Args:
            df: DataFrame with timestamp index
            
        Yields:
            Tuple of (train_df, test_df, fold_number)
        """
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("DataFrame must have DatetimeIndex")
        
        # Sort by index
        df = df.sort_index()
        
        # Calculate number of folds
        total_hours = (df.index[-1] - df.index[0]).total_seconds() / 3600
        n_folds = int((total_hours - self.train_window) / self.step_size)
        
        logger.info(f"Generating {n_folds} walk-forward folds")
        
        for fold in range(n_folds):
            # Calculate fold boundaries
            fold_start = df.index[0] + timedelta(hours=fold * self.step_size)
            train_end = fold_start + timedelta(hours=self.train_window)
            
            # Purge period: remove data immediately after training
            test_start = train_end + timedelta(hours=self.purge_period)
            test_end = test_start + timedelta(hours=self.test_window)
            
            # Embargo period: remove data at end of test set
            embargo_end = test_end + timedelta(hours=self.embargo_period)
            
            # Check if we have enough data
            if test_end > df.index[-1]:
                logger.warning(f"Fold {fold}: Not enough data for test set, skipping")
                continue
            
            # Create train/test splits
            train_mask = (df.index >= fold_start) & (df.index < train_end)
            test_mask = (df.index >= test_start) & (df.index < test_end)
            
            train_df = df[train_mask].copy()
            test_df = df[test_mask].copy()
            
            if len(train_df) < 100 or len(test_df) < 10:
                logger.warning(f"Fold {fold}: Insufficient data (train={len(train_df)}, test={len(test_df)}), skipping")
                continue
            
            logger.info(f"Fold {fold}: train={len(train_df)}, test={len(test_df)}, "
                       f"period={fold_start} to {test_end}")
            
            yield train_df, test_df, fold
    
    def get_purge_mask(self, df: pd.DataFrame, 
                       train_end: datetime) -> pd.Series:
        """Get mask for purging period.
        
        Args:
            df: DataFrame with timestamp index
            train_end: End of training period
            
        Returns:
            Boolean series indicating purge period
        """
        purge_end = train_end + timedelta(hours=self.purge_period)
        return (df.index > train_end) & (df.index <= purge_end)
    
    def get_embargo_mask(self, df: pd.DataFrame,
                         test_end: datetime) -> pd.Series:
        """Get mask for embargo period.
        
        Args:
            df: DataFrame with timestamp index
            test_end: End of test period
            
        Returns:
            Boolean series indicating embargo period
        """
        embargo_end = test_end + timedelta(hours=self.embargo_period)
        return (df.index > test_end) & (df.index <= embargo_end)
    
    def calculate_purge_ratio(self, df: pd.DataFrame) -> float:
        """Calculate the ratio of data lost to purging/embargo.
        
        Args:
            df: DataFrame with timestamp index
            
        Returns:
            Ratio of data lost (0 to 1)
        """
        total_data = len(df)
        purged_data = 0
        
        for train_df, test_df, _ in self.generate_splits(df):
            # This is approximate
            purged_data += self.purge_period + self.embargo_period
        
        return purged_data / total_data if total_data > 0 else 0


class CombinatorialPurgedCV:
    """Combinatorial purged cross-validation for backtesting."""
    
    def __init__(self, n_splits: int = 5, purge_period: int = 24):
        self.n_splits = n_splits
        self.purge_period = purge_period
    
    def generate_splits(self, df: pd.DataFrame) -> Iterator[Tuple[pd.DataFrame, pd.DataFrame, int]]:
        """Generate combinatorial splits.
        
        Args:
            df: DataFrame with timestamp index
            
        Yields:
            Tuple of (train_df, test_df, fold_number)
        """
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("DataFrame must have DatetimeIndex")
        
        df = df.sort_index()
        
        # Split data into groups
        group_size = len(df) // self.n_splits
        
        for i in range(self.n_splits):
            # Test set is one group
            test_start_idx = i * group_size
            test_end_idx = (i + 1) * group_size if i < self.n_splits - 1 else len(df)
            
            test_df = df.iloc[test_start_idx:test_end_idx].copy()
            
            # Train set is all other groups
            train_indices = list(range(0, test_start_idx)) + list(range(test_end_idx, len(df)))
            train_df = df.iloc[train_indices].copy()
            
            # Apply purging
            test_start_time = test_df.index[0]
            purge_mask = train_df.index >= (test_start_time - timedelta(hours=self.purge_period))
            train_df = train_df[~purge_mask]
            
            logger.info(f"Fold {i}: train={len(train_df)}, test={len(test_df)}")
            
            yield train_df, test_df, i


def create_walk_forward_splits(df: pd.DataFrame, 
                                config: Optional[dict] = None) -> List[Tuple[pd.DataFrame, pd.DataFrame, int]]:
    """Convenience function to create walk-forward splits.
    
    Args:
        df: DataFrame with timestamp index
        config: Optional configuration dict
        
    Returns:
        List of (train_df, test_df, fold_number) tuples
    """
    if config is None:
        pwf = PurgedWalkForward.from_config()
    else:
        pwf = PurgedWalkForward(**config)
    
    return list(pwf.generate_splits(df))