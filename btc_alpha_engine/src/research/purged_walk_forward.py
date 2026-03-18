"""Purged walk-forward validation for BTC Alpha Engine.

Implements strict walk-forward validation with purging and embargo periods
to prevent data leakage in time series.
"""
from datetime import datetime, timedelta
from typing import Any, Dict, Iterator, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.common.config import load_walk_forward_config
from src.common.logging import get_logger

logger = get_logger(__name__)


class PurgedWalkForward:
    """Purged walk-forward cross-validation for time series."""
    
    def __init__(
        self,
        n_splits: int = 5,
        purge_period: int = 24,  # hours
        embargo_period: int = 12,  # hours
        train_window: int = 720,  # hours (30 days)
        test_window: int = 168,  # hours (7 days)
        step_size: int = 24,  # hours
    ):
        self.n_splits = n_splits
        self.purge_period = timedelta(hours=purge_period)
        self.embargo_period = timedelta(hours=embargo_period)
        self.train_window = timedelta(hours=train_window)
        self.test_window = timedelta(hours=test_window)
        self.step_size = timedelta(hours=step_size)
        
        logger.info(
            "Initialized purged walk-forward",
            n_splits=n_splits,
            purge_hours=purge_period,
            embargo_hours=embargo_period,
            train_hours=train_window,
            test_hours=test_window,
        )
    
    @classmethod
    def from_config(cls) -> "PurgedWalkForward":
        """Create instance from configuration."""
        config = load_walk_forward_config()
        return cls(
            n_splits=config["n_folds"],
            purge_period=config["purge_period"],
            embargo_period=config["embargo_period"],
            train_window=config["train_window"],
            test_window=config["test_window"],
            step_size=config["step_size"],
        )
    
    def split(
        self,
        df: pd.DataFrame,
        timestamp_col: str = "timestamp",
    ) -> Iterator[Tuple[pd.DataFrame, pd.DataFrame, Dict]]:
        """Generate train/test splits with purging and embargo.
        
        Args:
            df: DataFrame with time series data
            timestamp_col: Column name for timestamps
            
        Yields:
            Tuple of (train_df, test_df, fold_info)
        """
        df = df.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df = df.sort_values(timestamp_col)
        
        min_date = df[timestamp_col].min()
        max_date = df[timestamp_col].max()
        
        logger.info(
            "Generating walk-forward splits",
            min_date=min_date,
            max_date=max_date,
            n_splits=self.n_splits,
        )
        
        for fold in range(self.n_splits):
            # Calculate fold boundaries
            fold_start = min_date + fold * self.step_size
            train_start = fold_start
            train_end = train_start + self.train_window
            
            # Purge period after train
            purge_start = train_end
            purge_end = train_end + self.purge_period
            
            # Test period
            test_start = purge_end + self.embargo_period
            test_end = test_start + self.test_window
            
            # Check if we have enough data
            if test_end > max_date:
                logger.warning(
                    "Insufficient data for fold, stopping",
                    fold=fold,
                    test_end=test_end,
                    max_date=max_date,
                )
                break
            
            # Create masks
            train_mask = (
                (df[timestamp_col] >= train_start) &
                (df[timestamp_col] < train_end)
            )
            
            test_mask = (
                (df[timestamp_col] >= test_start) &
                (df[timestamp_col] < test_end)
            )
            
            train_df = df[train_mask].copy()
            test_df = df[test_mask].copy()
            
            fold_info = {
                "fold": fold,
                "train_start": train_start,
                "train_end": train_end,
                "test_start": test_start,
                "test_end": test_end,
                "train_samples": len(train_df),
                "test_samples": len(test_df),
            }
            
            logger.info(
                "Generated fold",
                fold=fold,
                train_samples=len(train_df),
                test_samples=len(test_df),
            )
            
            yield train_df, test_df, fold_info
    
    def get_purge_mask(
        self,
        df: pd.DataFrame,
        train_end: datetime,
        timestamp_col: str = "timestamp",
    ) -> pd.Series:
        """Get mask for purge period.
        
        Args:
            df: DataFrame with timestamps
            train_end: End of training period
            timestamp_col: Column name for timestamps
            
        Returns:
            Boolean series indicating purge period
        """
        purge_end = train_end + self.purge_period
        return (df[timestamp_col] >= train_end) & (df[timestamp_col] < purge_end)
    
    def get_embargo_mask(
        self,
        df: pd.DataFrame,
        purge_end: datetime,
        timestamp_col: str = "timestamp",
    ) -> pd.Series:
        """Get mask for embargo period.
        
        Args:
            df: DataFrame with timestamps
            purge_end: End of purge period
            timestamp_col: Column name for timestamps
            
        Returns:
            Boolean series indicating embargo period
        """
        embargo_end = purge_end + self.embargo_period
        return (df[timestamp_col] >= purge_end) & (df[timestamp_col] < embargo_end)