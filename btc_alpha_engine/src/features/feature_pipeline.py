"""Feature pipeline for BTC Alpha Engine."""
from typing import List, Optional

import pandas as pd

from src.common.logging import get_logger
from src.features.price_features import PriceFeatureEngineer
from src.features.funding_features import FundingFeatureEngineer
from src.features.oi_features import OIFeatureEngineer
from src.features.liquidation_features import LiquidationFeatureEngineer
from src.features.flow_features import FlowFeatureEngineer
from src.features.regime_features import RegimeFeatureEngineer

logger = get_logger(__name__)


class FeaturePipeline:
    """Pipeline for feature engineering."""
    
    def __init__(self):
        self.price_engineer = PriceFeatureEngineer()
        self.funding_engineer = FundingFeatureEngineer()
        self.oi_engineer = OIFeatureEngineer()
        self.liquidation_engineer = LiquidationFeatureEngineer()
        self.flow_engineer = FlowFeatureEngineer()
        self.regime_engineer = RegimeFeatureEngineer()
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run full feature engineering pipeline.
        
        Args:
            df: DataFrame with raw data
            
        Returns:
            DataFrame with engineered features
        """
        logger.info("Starting feature engineering pipeline", rows=len(df))
        
        df = df.copy()
        
        # Price features (always required)
        df = self.price_engineer.engineer_features(df)
        
        # Funding features
        df = self.funding_engineer.engineer_features(df)
        
        # OI features
        df = self.oi_engineer.engineer_features(df)
        
        # Liquidation features
        df = self.liquidation_engineer.engineer_features(df)
        
        # Flow features
        df = self.flow_engineer.engineer_features(df)
        
        # Regime features (depends on previous features)
        df = self.regime_engineer.engineer_features(df)
        
        # Drop rows with too many NaN values
        min_non_null = int(len(df.columns) * 0.5)  # At least 50% non-null
        df = df.dropna(thresh=min_non_null)
        
        logger.info(
            "Feature engineering complete",
            input_rows=len(df),
            output_rows=len(df),
            features=len(df.columns),
        )
        
        return df
    
    def get_feature_columns(self, df: pd.DataFrame) -> List[str]:
        """Get list of feature columns (excluding metadata).
        
        Args:
            df: DataFrame with features
            
        Returns:
            List of feature column names
        """
        exclude = ["timestamp", "symbol", "open", "high", "low", "close", "volume"]
        
        return [col for col in df.columns if col not in exclude]