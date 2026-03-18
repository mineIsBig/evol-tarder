"""Feature pipeline for BTC Alpha Engine."""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

from src.common.logging import get_logger
from src.features.price_features import PriceFeatureCalculator
from src.features.funding_features import FundingFeatureCalculator
from src.features.oi_features import OIFeatureCalculator
from src.features.liquidation_features import LiquidationFeatureCalculator
from src.features.flow_features import FlowFeatureCalculator
from src.features.regime_features import RegimeFeatureCalculator

logger = get_logger(__name__)


class FeaturePipeline:
    """Pipeline for calculating all features."""
    
    def __init__(self):
        self.price_calc = PriceFeatureCalculator()
        self.funding_calc = FundingFeatureCalculator()
        self.oi_calc = OIFeatureCalculator()
        self.liq_calc = LiquidationFeatureCalculator()
        self.flow_calc = FlowFeatureCalculator()
        self.regime_calc = RegimeFeatureCalculator()
        
        self.feature_names = []
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all features from raw data."""
        logger.info("Starting feature calculation pipeline")
        
        features = df.copy()
        
        # Calculate price features
        features = self.price_calc.calculate_features(features)
        
        # Calculate funding features
        features = self.funding_calc.calculate_features(features)
        
        # Calculate OI features
        features = self.oi_calc.calculate_features(features)
        
        # Calculate liquidation features
        features = self.liq_calc.calculate_features(features)
        
        # Calculate flow features
        features = self.flow_calc.calculate_features(features)
        
        # Calculate regime features
        features = self.regime_calc.calculate_features(features)
        
        # Calculate interaction features
        features = self._calculate_interaction_features(features)
        
        # Drop rows with NaN values (from rolling calculations)
        features = features.dropna()
        
        logger.info(f"Feature calculation complete: {len(features)} rows, {len(features.columns)} columns")
        
        return features
    
    def _calculate_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate interaction features between different feature types."""
        features = df.copy()
        
        # Funding x OI interaction
        if 'funding_rate' in features.columns and 'oi_change_1h' in features.columns:
            features['funding_oi_interaction'] = features['funding_rate'] * features['oi_change_1h']
        
        # Liquidation x taker flow interaction
        if 'total_liquidation_usd' in features.columns and 'taker_ratio' in features.columns:
            features['liq_flow_interaction'] = features['total_liquidation_usd'] * features['taker_ratio']
        
        # Volatility x funding interaction
        if 'volatility_24h' in features.columns and 'funding_rate' in features.columns:
            features['vol_funding_interaction'] = features['volatility_24h'] * features['funding_rate']
        
        # Price momentum x OI change
        if 'momentum_1h' in features.columns and 'oi_change_1h' in features.columns:
            features['mom_oi_interaction'] = features['momentum_1h'] * features['oi_change_1h']
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Get list of all feature names."""
        if not self.feature_names:
            self.feature_names = []
            self.feature_names.extend(self.price_calc.get_feature_names())
            self.feature_names.extend(self.funding_calc.get_feature_names())
            self.feature_names.extend(self.oi_calc.get_feature_names())
            self.feature_names.extend(self.liq_calc.get_feature_names())
            self.feature_names.extend(self.flow_calc.get_feature_names())
            self.feature_names.extend(self.regime_calc.get_feature_names())
            # Add interaction features
            self.feature_names.extend([
                'funding_oi_interaction',
                'liq_flow_interaction',
                'vol_funding_interaction',
                'mom_oi_interaction'
            ])
        return self.feature_names
    
    def get_feature_matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        """Get feature matrix (only feature columns, no raw data)."""
        feature_names = self.get_feature_names()
        available_features = [f for f in feature_names if f in df.columns]
        
        if len(available_features) < len(feature_names):
            missing = set(feature_names) - set(available_features)
            logger.warning(f"Missing features: {missing}")
        
        return df[available_features].copy()
