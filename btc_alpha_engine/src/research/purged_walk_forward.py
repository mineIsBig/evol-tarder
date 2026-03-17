"""Purged walk-forward validation for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any
from datetime import datetime, timedelta

from ..common.logging import get_logger


class PurgedWalkForward:
    """Implement purged walk-forward validation with embargo periods."""
    
    def __init__(
        self,
        train_window: int = 720,  # 30 days in hours
        test_window: int = 168,   # 7 days in hours
        purge_period: int = 24,   # 1 day in hours
        embargo_period: int = 12, # 12 hours
        step_size: int = 24,      # 1 day in hours
    ):
        self.train_window = train_window
        self.test_window = test_window
        self.purge_period = purge_period
        self.embargo_period = embargo_period
        self.step_size = step_size
        self.logger = get_logger(__name__)
    
    def generate_splits(
        self, 
        data: pd.DataFrame
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """Generate train/test splits with purging and embargo."""
        splits = []
        
        # Sort by index (timestamp)
        data = data.sort_index()
        
        # Calculate number of splits
        total_hours = len(data)
        n_splits = (total_hours - self.train_window - self.test_window) // self.step_size
        
        if n_splits <= 0:
            self.logger.warning("Not enough data for walk-forward validation")
            return splits
        
        for i in range(n_splits):
            # Calculate indices
            train_start = i * self.step_size
            train_end = train_start + self.train_window
            
            # Apply purge period
            test_start = train_end + self.purge_period
            test_end = test_start + self.test_window
            
            # Apply embargo period to test set
            test_end = test_end - self.embargo_period
            
            # Check bounds
            if test_end > len(data):
                break
            
            # Create splits
            train_data = data.iloc[train_start:train_end]
            test_data = data.iloc[test_start:test_end]
            
            if len(train_data) > 0 and len(test_data) > 0:
                splits.append((train_data, test_data))
                self.logger.info(
                    f"Split {len(splits)}: Train {train_start}-{train_end}, "
                    f"Test {test_start}-{test_end}"
                )
        
        self.logger.info(f"Generated {len(splits)} walk-forward splits")
        return splits
    
    def validate_no_leakage(
        self, 
        train_data: pd.DataFrame, 
        test_data: pd.DataFrame
    ) -> bool:
        """Validate that there is no data leakage between train and test."""
        # Check for overlapping indices
        train_indices = set(train_data.index)
        test_indices = set(test_data.index)
        
        overlap = train_indices.intersection(test_indices)
        
        if overlap:
            self.logger.error(f"Data leakage detected: {len(overlap)} overlapping indices")
            return False
        
        # Check purge period
        if len(train_data) > 0 and len(test_data) > 0:
            train_end = train_data.index[-1]
            test_start = test_data.index[0]
            
            gap_hours = (test_start - train_end).total_seconds() / 3600
            
            if gap_hours < self.purge_period:
                self.logger.error(
                    f"Purge period violation: gap is {gap_hours}h, "
                    f"required {self.purge_period}h"
                )
                return False
        
        return True
