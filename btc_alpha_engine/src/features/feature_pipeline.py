"""Feature pipeline for BTC Alpha Engine.

This module orchestrates the feature engineering process by combining
all feature modules and creating a unified feature set.
"""
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.logging import get_logger
from src.features.price_features import PriceFeatureEngineer
from src.features.funding_features import FundingFeatureEngineer
from src.features.oi_features import OIFeatureEngineer
from src.features.liquidation_features import LiquidationFeatureEngineer
from src.features.flow_features import FlowFeatureEngineer
from src.features.regime_features import RegimeFeatureEngineer

logger = get_logger(__name__)


class FeaturePipeline:
    """Pipeline for generating all features from raw data."""
    
    def __init__(self):
        self.price_engineer = PriceFeatureEngineer()
        self.funding_engineer = FundingFeatureEngineer()
        self.oi_engineer = OIFeatureEngineer()
        self.liquidation_engineer = LiquidationFeatureEngineer()
        self.flow_engineer = FlowFeatureEngineer()
        self.regime_engineer = RegimeFeatureEngineer()
        
        self.feature_names: List[str] = []
    
    def engineer_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer price-based features.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with price features
        """
        return self.price_engineer.engineer_all_features(df)
    
    def engineer_derivatives_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer derivatives-based features.
        
        Args:
            df: DataFrame with funding, OI, liquidation, flow data
            
        Returns:
            DataFrame with derivatives features
        """
        # Funding features
        if "funding_rate" in df.columns:
            df = self.funding_engineer.engineer_all_features(df)
        
        # OI features
        if "open_interest" in df.columns:
            df = self.oi_engineer.engineer_all_features(df)
        
        # Liquidation features
        if any(col in df.columns for col in ["long_liquidation_quantity", "total_liquidation_quantity"]):
            df = self.liquidation_engineer.engineer_all_features(df)
        
        # Flow features
        if "buy_volume" in df.columns and "sell_volume" in df.columns:
            df = self.flow_engineer.engineer_all_features(df)
        
        return df
    
    def engineer_regime_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer regime-based features.
        
        Args:
            df: DataFrame with all features
            
        Returns:
            DataFrame with regime features
        """
        return self.regime_engineer.engineer_all_features(df)
    
    def engineer_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer interaction features between different feature types.
        
        Args:
            df: DataFrame with all features
            
        Returns:
            DataFrame with interaction features
        """
        df = df.copy()
        
        # Price-Funding interaction
        if "return_1h" in df.columns and "funding_rate" in df.columns:
            df["price_funding_interaction"] = df["return_1h"] * df["funding_rate"]
        
        # Volatility-Liquidation interaction
        if "realized_vol_24h" in df.columns and "liq_total" in df.columns:
            df["vol_liq_interaction"] = df["realized_vol_24h"] * df["liq_total"]
        
        # OI-Flow interaction
        if "oi_pct_change_1h" in df.columns and "flow_net" in df.columns:
            df["oi_flow_interaction"] = df["oi_pct_change_1h"] * df["flow_net"]
        
        # Trend-Funding interaction
        if "trend_strength_24h" in df.columns and "funding_rate" in df.columns:
            df["trend_funding_interaction"] = df["trend_strength_24h"] * df["funding_rate"]
        
        return df
    
    def run_full_pipeline(self, 
                          price_df: pd.DataFrame,
                          funding_df: Optional[pd.DataFrame] = None,
                          oi_df: Optional[pd.DataFrame] = None,
                          liquidation_df: Optional[pd.DataFrame] = None,
                          flow_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Run the full feature engineering pipeline.
        
        Args:
            price_df: DataFrame with OHLCV data
            funding_df: Optional DataFrame with funding data
            oi_df: Optional DataFrame with OI data
            liquidation_df: Optional DataFrame with liquidation data
            flow_df: Optional DataFrame with flow data
            
        Returns:
            DataFrame with all engineered features
        """
        logger.info("Starting full feature engineering pipeline...")
        
        # Start with price features
        df = self.engineer_price_features(price_df.copy())
        
        # Merge derivatives data if available
        if funding_df is not None:
            df = df.merge(funding_df, on="timestamp", how="left")
        
        if oi_df is not None:
            df = df.merge(oi_df, on="timestamp", how="left")
        
        if liquidation_df is not None:
            df = df.merge(liquidation_df, on="timestamp", how="left")
        
        if flow_df is not None:
            df = df.merge(flow_df, on="timestamp", how="left")
        
        # Engineer derivatives features
        df = self.engineer_derivatives_features(df)
        
        # Engineer regime features
        df = self.engineer_regime_features(df)
        
        # Engineer interaction features
        df = self.engineer_interaction_features(df)
        
        # Store feature names
        self.feature_names = [c for c in df.columns if c not in ["timestamp", "open", "high", "low", "close", "volume"]]
        
        logger.info(f"Pipeline complete. Generated {len(self.feature_names)} features")
        
        return df
    
    def get_feature_names(self) -> List[str]:
        """Get list of feature names from last pipeline run.
        
        Returns:
            List of feature names
        """
        return self.feature_names
    
    def select_features(self, df: pd.DataFrame, 
                        feature_names: Optional[List[str]] = None,
                        exclude_cols: Optional[List[str]] = None) -> pd.DataFrame:
        """Select specific features from DataFrame.
        
        Args:
            df: DataFrame with features
            feature_names: List of features to select (None = all)
            exclude_cols: List of columns to exclude
            
        Returns:
            DataFrame with selected features
        """
        if feature_names is None:
            feature_names = [c for c in df.columns if c not in ["timestamp", "open", "high", "low", "close", "volume"]]
        
        if exclude_cols:
            feature_names = [f for f in feature_names if f not in exclude_cols]
        
        # Always include timestamp
        if "timestamp" in df.columns and "timestamp" not in feature_names:
            feature_names = ["timestamp"] + feature_names
        
        return df[feature_names]
    
    def handle_missing_values(self, df: pd.DataFrame, 
                              method: str = "ffill",
                              max_gap_hours: int = 6) -> pd.DataFrame:
        """Handle missing values in features.
        
        Args:
            df: DataFrame with features
            method: Method for filling missing values
            max_gap_hours: Maximum gap to fill
            
        Returns:
            DataFrame with missing values handled
        """
        df = df.copy()
        
        # Forward fill up to max_gap_hours
        if method == "ffill":
            df = df.fillna(method="ffill", limit=max_gap_hours)
        elif method == "interpolate":
            df = df.interpolate(method="time", limit=max_gap_hours)
        elif method == "zero":
            df = df.fillna(0)
        
        # Drop rows with remaining NaNs
        df = df.dropna()
        
        return df


def run_feature_pipeline(price_df: pd.DataFrame,
                         funding_df: Optional[pd.DataFrame] = None,
                         oi_df: Optional[pd.DataFrame] = None,
                         liquidation_df: Optional[pd.DataFrame] = None,
                         flow_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Convenience function to run the full feature pipeline.
    
    Args:
        price_df: DataFrame with OHLCV data
        funding_df: Optional DataFrame with funding data
        oi_df: Optional DataFrame with OI data
        liquidation_df: Optional DataFrame with liquidation data
        flow_df: Optional DataFrame with flow data
        
    Returns:
        DataFrame with all engineered features
    """
    pipeline = FeaturePipeline()
    return pipeline.run_full_pipeline(price_df, funding_df, oi_df, liquidation_df, flow_df)