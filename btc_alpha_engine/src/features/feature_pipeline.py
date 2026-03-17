"""Feature pipeline for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict, List

from .price_features import PriceFeatureEngineer
from .funding_features import FundingFeatureEngineer
from .oi_features import OIFeatureEngineer
from .liquidation_features import LiquidationFeatureEngineer
from .flow_features import FlowFeatureEngineer
from .regime_features import RegimeFeatureEngineer
from ..common.logging import get_logger


class FeaturePipeline:
    """Orchestrate feature engineering pipeline."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Initialize feature engineers
        self.price_engineer = PriceFeatureEngineer()
        self.funding_engineer = FundingFeatureEngineer()
        self.oi_engineer = OIFeatureEngineer()
        self.liquidation_engineer = LiquidationFeatureEngineer()
        self.flow_engineer = FlowFeatureEngineer()
        self.regime_engineer = RegimeFeatureEngineer()
    
    def engineer_all_features(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Engineer all features from raw data."""
        all_features = []
        
        # Price features
        if "price" in data and not data["price"].empty:
            price_features = self.price_engineer.engineer_features(data["price"])
            all_features.append(price_features)
        
        # Funding features
        if "funding" in data and not data["funding"].empty:
            funding_features = self.funding_engineer.engineer_features(data["funding"])
            all_features.append(funding_features)
        
        # Open interest features
        if "oi" in data and not data["oi"].empty:
            oi_features = self.oi_engineer.engineer_features(data["oi"])
            all_features.append(oi_features)
        
        # Liquidation features
        if "liquidations" in data and not data["liquidations"].empty:
            liq_features = self.liquidation_engineer.engineer_features(data["liquidations"])
            all_features.append(liq_features)
        
        # Flow features
        if "flow" in data and not data["flow"].empty:
            flow_features = self.flow_engineer.engineer_features(data["flow"])
            all_features.append(flow_features)
        
        # Regime features (requires multiple data sources)
        combined_data = self._combine_data(data)
        if not combined_data.empty:
            regime_features = self.regime_engineer.engineer_features(combined_data)
            all_features.append(regime_features)
        
        # Combine all features
        if not all_features:
            return pd.DataFrame()
        
        # Align all features to common index
        combined_features = pd.concat(all_features, axis=1)
        
        # Remove duplicate columns
        combined_features = combined_features.loc[:, ~combined_features.columns.duplicated()]
        
        # Forward fill missing values
        combined_features = combined_features.ffill()
        
        # Drop rows with too many NaN values
        combined_features = combined_features.dropna(thresh=len(combined_features.columns) * 0.5)
        
        self.logger.info(f"Combined {len(combined_features.columns)} features from {len(all_features)} sources")
        
        return combined_features
    
    def _combine_data(self, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Combine data from multiple sources for regime detection."""
        combined = pd.DataFrame()
        
        for key, df in data.items():
            if not df.empty:
                if combined.empty:
                    combined = df.copy()
                else:
                    combined = combined.join(df, how="outer", rsuffix=f"_{key}")
        
        return combined.ffill()
    
    def get_feature_names(self) -> List[str]:
        """Get list of all feature names."""
        # This would need to be called after features are engineered
        # For now, return empty list
        return []
