"""Dataset builder for BTC Alpha Engine."""
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class DatasetBuilder:
    """Build training datasets from features and labels."""
    
    def __init__(self):
        pass
    
    def build_dataset(
        self,
        features_df: pd.DataFrame,
        labels_df: pd.DataFrame,
        timestamp_col: str = "timestamp",
        label_col: str = "label_ternary_1h",
        feature_cols: Optional[List[str]] = None,
        min_samples: int = 100,
    ) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
        """Build training dataset.
        
        Args:
            features_df: DataFrame with features
            labels_df: DataFrame with labels
            timestamp_col: Column name for timestamps
            label_col: Column name for labels
            feature_cols: List of feature columns (None = all except timestamp)
            min_samples: Minimum number of samples required
            
        Returns:
            Tuple of (X, y, feature_names)
        """
        # Merge features and labels on timestamp
        df = pd.merge(
            features_df,
            labels_df[[timestamp_col, label_col]],
            on=timestamp_col,
            how="inner",
        )
        
        logger.info(
            "Merged features and labels",
            features_rows=len(features_df),
            labels_rows=len(labels_df),
            merged_rows=len(df),
        )
        
        # Drop rows with missing labels
        df = df.dropna(subset=[label_col])
        
        if len(df) < min_samples:
            raise ValueError(
                f"Insufficient samples after merging: {len(df)} < {min_samples}"
            )
        
        # Select feature columns
        if feature_cols is None:
            feature_cols = [
                col for col in df.columns
                if col not in [timestamp_col, label_col, "symbol", "open", "high", "low", "close", "volume"]
            ]
        
        # Filter to numeric columns only
        numeric_cols = df[feature_cols].select_dtypes(include=[np.number]).columns.tolist()
        
        # Drop rows with missing features
        df = df.dropna(subset=numeric_cols)
        
        if len(df) < min_samples:
            raise ValueError(
                f"Insufficient samples after dropping NaN: {len(df)} < {min_samples}"
            )
        
        X = df[numeric_cols]
        y = df[label_col]
        
        logger.info(
            "Built dataset",
            samples=len(X),
            features=len(numeric_cols),
            label_distribution=y.value_counts().to_dict(),
        )
        
        return X, y, numeric_cols
    
    def prepare_inference_data(
        self,
        features_df: pd.DataFrame,
        feature_names: List[str],
        timestamp_col: str = "timestamp",
    ) -> pd.DataFrame:
        """Prepare data for inference.
        
        Args:
            features_df: DataFrame with features
            feature_names: List of required feature names
            timestamp_col: Column name for timestamps
            
        Returns:
            DataFrame with required features
        """
        # Check for missing features
        missing = set(feature_names) - set(features_df.columns)
        if missing:
            logger.warning("Missing features for inference", missing=list(missing))
            # Fill missing features with 0
            for col in missing:
                features_df[col] = 0.0
        
        # Select only required features
        X = features_df[feature_names].copy()
        
        # Fill any remaining NaN
        X = X.fillna(0.0)
        
        return X
    
    def split_by_time(
        self,
        df: pd.DataFrame,
        train_frac: float = 0.8,
        timestamp_col: str = "timestamp",
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split data by time.
        
        Args:
            df: DataFrame with timestamp column
            train_frac: Fraction for training
            timestamp_col: Column name for timestamps
            
        Returns:
            Tuple of (train_df, test_df)
        """
        df = df.sort_values(timestamp_col)
        
        split_idx = int(len(df) * train_frac)
        train_df = df.iloc[:split_idx].copy()
        test_df = df.iloc[split_idx:].copy()
        
        logger.info(
            "Split data by time",
            train_samples=len(train_df),
            test_samples=len(test_df),
            train_end=train_df[timestamp_col].max(),
            test_start=test_df[timestamp_col].min(),
        )
        
        return train_df, test_df