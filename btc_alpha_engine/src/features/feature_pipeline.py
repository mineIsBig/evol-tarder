#!/usr/bin/env python3
"""Feature pipeline for BTC Alpha Engine."""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger
from src.features.price_features import calculate_price_features
from src.features.funding_features import calculate_funding_features
from src.features.oi_features import calculate_oi_features
from src.features.liquidation_features import calculate_liquidation_features
from src.features.flow_features import calculate_taker_features
from src.features.regime_features import calculate_regime_features

logger = get_logger(__name__)


def calculate_interaction_features(features_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate interaction features between different data types."""
    interactions = pd.DataFrame(index=features_df.index)
    
    # Funding x OI interaction
    if 'funding_level' in features_df.columns and 'oi_level' in features_df.columns:
        interactions['funding_oi_interaction'] = features_df['funding_level'] * features_df['oi_level']
    
    # Liquidation x Taker flow interaction
    if 'liq_total' in features_df.columns and 'taker_imbalance' in features_df.columns:
        interactions['liq_taker_interaction'] = features_df['liq_total'] * features_df['taker_imbalance']
    
    # Volatility x Funding interaction
    if 'vol_24h' in features_df.columns and 'funding_level' in features_df.columns:
        interactions['vol_funding_interaction'] = features_df['vol_24h'] * features_df['funding_level']
    
    # RSI x OI change interaction
    if 'rsi_14' in features_df.columns and 'oi_change_24h' in features_df.columns:
        interactions['rsi_oi_interaction'] = features_df['rsi_14'] * features_df['oi_change_24h']
    
    return interactions


def run_feature_pipeline(price_df: pd.DataFrame, 
                         funding_df: Optional[pd.DataFrame] = None,
                         oi_df: Optional[pd.DataFrame] = None,
                         liquidation_df: Optional[pd.DataFrame] = None,
                         flow_df: Optional[pd.DataFrame] = None,
                         long_short_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Run complete feature pipeline."""
    logger.info("Starting feature pipeline")
    
    all_features = pd.DataFrame(index=price_df.index)
    
    # Price features
    logger.info("Calculating price features")
    price_features = calculate_price_features(price_df)
    all_features = pd.concat([all_features, price_features], axis=1)
    
    # Funding features
    if funding_df is not None and not funding_df.empty:
        logger.info("Calculating funding features")
        funding_features = calculate_funding_features(funding_df)
        all_features = pd.concat([all_features, funding_features], axis=1)
    
    # OI features
    if oi_df is not None and not oi_df.empty:
        logger.info("Calculating OI features")
        oi_features = calculate_oi_features(oi_df, price_df)
        all_features = pd.concat([all_features, oi_features], axis=1)
    
    # Liquidation features
    if liquidation_df is not None and not liquidation_df.empty:
        logger.info("Calculating liquidation features")
        liq_features = calculate_liquidation_features(liquidation_df)
        all_features = pd.concat([all_features, liq_features], axis=1)
    
    # Flow features
    if flow_df is not None and not flow_df.empty:
        logger.info("Calculating flow features")
        flow_features = calculate_taker_features(flow_df, price_df['close'])
        all_features = pd.concat([all_features, flow_features], axis=1)
    
    # Regime features
    logger.info("Calculating regime features")
    regime_features = calculate_regime_features(
        price_df, funding_df, oi_df, liquidation_df, long_short_df
    )
    all_features = pd.concat([all_features, regime_features], axis=1)
    
    # Interaction features
    logger.info("Calculating interaction features")
    interactions = calculate_interaction_features(all_features)
    all_features = pd.concat([all_features, interactions], axis=1)
    
    # Clean up: drop rows with too many NaN values
    min_non_null = int(len(all_features.columns) * 0.5)  # At least 50% non-null
    all_features = all_features.dropna(thresh=min_non_null)
    
    logger.info(f"Feature pipeline complete. Shape: {all_features.shape}")
    
    return all_features


def get_feature_names(features_df: pd.DataFrame) -> List[str]:
    """Get list of feature names."""
    return features_df.columns.tolist()


def validate_features(features_df: pd.DataFrame) -> bool:
    """Validate feature DataFrame."""
    if features_df.empty:
        logger.error("Feature DataFrame is empty")
        return False
    
    if features_df.isnull().all().all():
        logger.error("All features are null")
        return False
    
    # Check for infinite values
    if np.isinf(features_df.select_dtypes(include=[np.number])).any().any():
        logger.error("Features contain infinite values")
        return False
    
    logger.info(f"Features validated. Shape: {features_df.shape}")
    return True
