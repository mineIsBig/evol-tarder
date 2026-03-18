#!/usr/bin/env python3
"""Purged walk-forward validation for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from src.common.log_config import get_logger
from src.common.config import load_walk_forward_config

logger = get_logger(__name__)


class PurgedWalkForward:
    """Purged walk-forward validation with embargo periods."""
    
    def __init__(self, 
                 purge_period: int = 24,
                 embargo_period: int = 12,
                 train_window: int = 720,
                 test_window: int = 168,
                 step_size: int = 24):
        self.purge_period = purge_period  # Hours to purge after train
        self.embargo_period = embargo_period  # Hours to embargo before test
        self.train_window = train_window  # Training window in hours
        self.test_window = test_window  # Test window in hours
        self.step_size = step_size  # Step size between folds
    
    @classmethod
    def from_config(cls) -> "PurgedWalkForward":
        """Create from configuration file."""
        config = load_walk_forward_config()
        return cls(
            purge_period=config['purge_period'],
            embargo_period=config['embargo_period'],
            train_window=config['train_window'],
            test_window=config['test_window'],
            step_size=config['step_size']
        )
    
    def generate_folds(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Generate train/test folds with purging and embargo."""
        if df.empty:
            logger.error("Empty DataFrame provided")
            return []
        
        # Ensure index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            logger.error("DataFrame index must be DatetimeIndex")
            return []
        
        folds = []
        start_time = df.index.min()
        end_time = df.index.max()
        
        current_train_start = start_time
        
        fold_num = 0
        while True:
            # Calculate train period
            train_start = current_train_start
            train_end = train_start + timedelta(hours=self.train_window)
            
            # Calculate purge period (no overlap between train and test)
            purge_end = train_end + timedelta(hours=self.purge_period)
            
            # Calculate embargo period (no lookahead)
            embargo_start = purge_end + timedelta(hours=self.embargo_period)
            
            # Calculate test period
            test_start = embargo_start
            test_end = test_start + timedelta(hours=self.test_window)
            
            # Check if we have enough data
            if test_end > end_time:
                break
            
            # Get indices for train and test
            train_mask = (df.index >= train_start) & (df.index < train_end)
            test_mask = (df.index >= test_start) & (df.index < test_end)
            
            train_indices = df[train_mask].index
            test_indices = df[test_mask].index
            
            if len(train_indices) < 100 or len(test_indices) < 10:
                logger.warning(f"Fold {fold_num} has insufficient data, skipping")
                current_train_start += timedelta(hours=self.step_size)
                continue
            
            fold = {
                'fold_num': fold_num,
                'train_start': train_start,
                'train_end': train_end,
                'test_start': test_start,
                'test_end': test_end,
                'train_indices': train_indices,
                'test_indices': test_indices,
                'n_train': len(train_indices),
                'n_test': len(test_indices)
            }
            
            folds.append(fold)
            
            logger.info(f"Generated fold {fold_num}: train={len(train_indices)}, test={len(test_indices)}")
            
            # Move to next fold
            current_train_start += timedelta(hours=self.step_size)
            fold_num += 1
        
        logger.info(f"Generated {len(folds)} folds total")
        return folds
    
    def get_purged_train_data(self, df: pd.DataFrame, test_start: datetime) -> pd.DataFrame:
        """Get training data purged of observations that overlap with test period."""
        # Remove data that could leak into test period
        purge_cutoff = test_start - timedelta(hours=self.purge_period)
        return df[df.index < purge_cutoff]
    
    def get_embargoed_test_data(self, df: pd.DataFrame, train_end: datetime) -> pd.DataFrame:
        """Get test data with embargo period applied."""
        # Remove data that could have lookahead bias
        embargo_start = train_end + timedelta(hours=self.embargo_period)
        return df[df.index >= embargo_start]


def validate_no_leakage(train_df: pd.DataFrame, test_df: pd.DataFrame) -> bool:
    """Validate that there is no data leakage between train and test."""
    # Check for overlapping indices
    overlap = set(train_df.index) & set(test_df.index)
    
    if overlap:
        logger.error(f"Data leakage detected: {len(overlap)} overlapping timestamps")
        return False
    
    logger.info("No data leakage detected")
    return True


def calculate_fold_statistics(fold: Dict[str, Any], 
                               train_df: pd.DataFrame,
                               test_df: pd.DataFrame) -> Dict[str, Any]:
    """Calculate statistics for a fold."""
    stats = {
        'fold_num': fold['fold_num'],
        'train_samples': len(train_df),
        'test_samples': len(test_df),
        'train_start': fold['train_start'].isoformat(),
        'train_end': fold['train_end'].isoformat(),
        'test_start': fold['test_start'].isoformat(),
        'test_end': fold['test_end'].isoformat()
    }
    
    # Calculate label distribution
    if 'label_24h' in train_df.columns:
        stats['train_label_dist'] = train_df['label_24h'].value_counts().to_dict()
    
    if 'label_24h' in test_df.columns:
        stats['test_label_dist'] = test_df['label_24h'].value_counts().to_dict()
    
    return stats


if __name__ == "__main__":
    # Test walk-forward
    import pandas as pd
    
    # Create sample data
    dates = pd.date_range(start='2023-01-01', periods=2000, freq='H')
    df = pd.DataFrame({
        'feature': np.random.randn(2000),
        'label_24h': np.random.choice([-1, 0, 1], 2000)
    }, index=dates)
    
    pwf = PurgedWalkForward.from_config()
    folds = pwf.generate_folds(df)
    
    print(f"Generated {len(folds)} folds")
    for fold in folds[:3]:
        print(f"Fold {fold['fold_num']}: train={fold['n_train']}, test={fold['n_test']}")
