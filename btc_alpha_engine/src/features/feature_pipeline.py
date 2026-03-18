"""Feature pipeline for BTC Alpha Engine.

Orchestrates the computation of all features from raw data.
"""
from typing import List, Optional, Dict, Any

import pandas as pd
import numpy as np

from src.common.logging import get_logger
from src.features.price_features import compute_price_features
from src.features.funding_features import compute_funding_features
from src.features.oi_features import compute_oi_features
from src.features.liquidation_features import compute_liquidation_features
from src.features.flow_features import compute_flow_features
from src.features.regime_features import compute_regime_features

logger = get_logger(__name__)


class FeaturePipeline:
    """Pipeline for computing all features from raw data."""
    
    def __init__(self):
        self.feature_columns: List[str] = []
    
    def process(
        self,
        price_df: pd.DataFrame,
        funding_df: Optional[pd.DataFrame] = None,
        oi_df: Optional[pd.DataFrame] = None,
        liquidation_df: Optional[pd.DataFrame] = None,
        flow_df: Optional[pd.DataFrame] = None,
        timestamp_col: str = "timestamp"
    ) -> pd.DataFrame:
        """Process all data sources and compute features.
        
        Args:
            price_df: DataFrame with price data
            funding_df: Optional DataFrame with funding data
            oi_df: Optional DataFrame with open interest data
            liquidation_df: Optional DataFrame with liquidation data
            flow_df: Optional DataFrame with taker flow data
            timestamp_col: Name of timestamp column
            
        Returns:
            DataFrame with all features merged
        """
        logger.info("Starting feature pipeline")
        
        # Start with price features
        features_df = compute_price_features(price_df.copy())
        
        # Add funding features
        if funding_df is not None and not funding_df.empty:
            funding_features = compute_funding_features(funding_df.copy())
            features_df = self._merge_features(
                features_df, funding_features, timestamp_col
            )
        
        # Add OI features
        if oi_df is not None and not oi_df.empty:
            oi_features = compute_oi_features(
                oi_df.copy(),
                oi_col="open_interest",
                price_col="close" if "close" in features_df.columns else None
            )
            features_df = self._merge_features(
                features_df, oi_features, timestamp_col
            )
        
        # Add liquidation features
        if liquidation_df is not None and not liquidation_df.empty:
            liq_features = compute_liquidation_features(liquidation_df.copy())
            features_df = self._merge_features(
                features_df, liq_features, timestamp_col
            )
        
        # Add flow features
        if flow_df is not None and not flow_df.empty:
            flow_features = compute_flow_features(
                flow_df.copy(),
                buy_col="taker_buy_volume",
                sell_col="taker_sell_volume",
                price_col="close" if "close" in features_df.columns else None
            )
            features_df = self._merge_features(
                features_df, flow_features, timestamp_col
            )
        
        # Add regime features
        regime_features = compute_regime_features(
            features_df.copy(),
            price_col="close" if "close" in features_df.columns else None,
            long_short_col="long_short_ratio" if "long_short_ratio" in features_df.columns else None,
            liq_col="total_liquidation_usd" if "total_liquidation_usd" in features_df.columns else None
        )
        
        # Merge regime features (avoid duplicates)
        regime_only = regime_features[[c for c in regime_features.columns
                                       if c.startswith("regime_") or c == timestamp_col]]
        features_df = self._merge_features(features_df, regime_only, timestamp_col)
        
        # Store feature column names
        self.feature_columns = [c for c in features_df.columns
                                if c not in [timestamp_col, "symbol", "open", "high", "low", "close", "volume"]]
        
        logger.info(f"Feature pipeline complete: {len(features_df)} rows, {len(self.feature_columns)} features")
        
        return features_df
    
    def _merge_features(
        self,
        base_df: pd.DataFrame,
        new_df: pd.DataFrame,
        timestamp_col: str
    ) -> pd.DataFrame:
        """Merge feature DataFrames on timestamp.
        
        Args:
            base_df: Base DataFrame
            new_df: New features to merge
            timestamp_col: Timestamp column name
            
        Returns:
            Merged DataFrame
        """
        # Ensure timestamp columns are datetime
        base_df[timestamp_col] = pd.to_datetime(base_df[timestamp_col])
        new_df[timestamp_col] = pd.to_datetime(new_df[timestamp_col])
        
        # Select only feature columns (exclude overlapping raw data columns)
        base_cols = set(base_df.columns)
        new_cols = [c for c in new_df.columns if c not in base_cols or c == timestamp_col]
        new_df = new_df[new_cols]
        
        # Merge
        merged = pd.merge(base_df, new_df, on=timestamp_col, how="left")
        
        return merged
    
    def get_feature_names(self) -> List[str]:
        """Get list of computed feature names.
        
        Returns:
            List of feature column names
        """
        return self.feature_columns.copy()
    
    def save_features(
        self,
        df: pd.DataFrame,
        filepath: str,
        format: str = "parquet"
    ) -> None:
        """Save features to file.
        
        Args:
            df: DataFrame with features
            filepath: Output file path
            format: File format ('parquet', 'csv', 'feather')
        """
        if format == "parquet":
            df.to_parquet(filepath)
        elif format == "csv":
            df.to_csv(filepath, index=False)
        elif format == "feather":
            df.to_feather(filepath)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Saved features to {filepath}")
    
    def load_features(self, filepath: str, format: str = "parquet") -> pd.DataFrame:
        """Load features from file.
        
        Args:
            filepath: Input file path
            format: File format ('parquet', 'csv', 'feather')
            
        Returns:
            DataFrame with features
        """
        if format == "parquet":
            df = pd.read_parquet(filepath)
        elif format == "csv":
            df = pd.read_csv(filepath)
        elif format == "feather":
            df = pd.read_feather(filepath)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Loaded features from {filepath}: {len(df)} rows")
        
        return df


def run_feature_pipeline(
    price_df: pd.DataFrame,
    funding_df: Optional[pd.DataFrame] = None,
    oi_df: Optional[pd.DataFrame] = None,
    liquidation_df: Optional[pd.DataFrame] = None,
    flow_df: Optional[pd.DataFrame] = None,
    timestamp_col: str = "timestamp"
) -> pd.DataFrame:
    """Convenience function to run the full feature pipeline.
    
    Args:
        price_df: DataFrame with price data
        funding_df: Optional DataFrame with funding data
        oi_df: Optional DataFrame with open interest data
        liquidation_df: Optional DataFrame with liquidation data
        flow_df: Optional DataFrame with taker flow data
        timestamp_col: Name of timestamp column
        
    Returns:
        DataFrame with all features
    """
    pipeline = FeaturePipeline()
    return pipeline.process(
        price_df=price_df,
        funding_df=funding_df,
        oi_df=oi_df,
        liquidation_df=liquidation_df,
        flow_df=flow_df,
        timestamp_col=timestamp_col
    )
