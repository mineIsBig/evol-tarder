#!/usr/bin/env python3
"""Model selection for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import numpy as np

from src.common.log_config import get_logger
from src.research.scoring import calculate_sharpe_ratio

logger = get_logger(__name__)


def select_best_model_by_sharpe(models: List[Dict[str, Any]], 
                                 min_sharpe: float = 0.5) -> Optional[Dict[str, Any]]:
    """Select best model based on Sharpe ratio."""
    if not models:
        return None
    
    # Filter models with sufficient Sharpe
    valid_models = [m for m in models if m.get('sharpe_ratio', 0) >= min_sharpe]
    
    if not valid_models:
        logger.warning(f"No models meet minimum Sharpe requirement of {min_sharpe}")
        return None
    
    # Select model with highest Sharpe
    best_model = max(valid_models, key=lambda x: x.get('sharpe_ratio', 0))
    
    logger.info(f"Selected model with Sharpe: {best_model.get('sharpe_ratio', 0):.4f}")
    
    return best_model


def select_best_model_by_accuracy(models: List[Dict[str, Any]],
                                   min_accuracy: float = 0.55) -> Optional[Dict[str, Any]]:
    """Select best model based on accuracy."""
    if not models:
        return None
    
    # Filter models with sufficient accuracy
    valid_models = [m for m in models if m.get('accuracy', 0) >= min_accuracy]
    
    if not valid_models:
        logger.warning(f"No models meet minimum accuracy requirement of {min_accuracy}")
        return None
    
    # Select model with highest accuracy
    best_model = max(valid_models, key=lambda x: x.get('accuracy', 0))
    
    logger.info(f"Selected model with accuracy: {best_model.get('accuracy', 0):.4f}")
    
    return best_model


def ensemble_model_predictions(models: List[Dict[str, Any]], 
                                X: np.ndarray,
                                weights: Optional[np.ndarray] = None) -> np.ndarray:
    """Ensemble predictions from multiple models."""
    if not models:
        raise ValueError("No models provided for ensemble")
    
    predictions = []
    
    for model_info in models:
        model = model_info.get('model')
        if model is None:
            continue
        
        pred = model.predict_proba(X)
        predictions.append(pred)
    
    if not predictions:
        raise ValueError("No valid models for ensemble")
    
    predictions = np.array(predictions)
    
    # Apply weights if provided
    if weights is not None:
        weights = weights / np.sum(weights)  # Normalize
        predictions = predictions * weights[:, np.newaxis, np.newaxis]
    
    # Average predictions
    ensemble_pred = np.mean(predictions, axis=0)
    
    return ensemble_pred


def calculate_model_consensus(models: List[Dict[str, Any]], 
                               X: np.ndarray,
                               consensus_threshold: float = 0.6) -> np.ndarray:
    """Calculate consensus across multiple models."""
    predictions = []
    
    for model_info in models:
        model = model_info.get('model')
        if model is None:
            continue
        
        pred = model.predict(X)
        predictions.append(pred)
    
    if not predictions:
        raise ValueError("No valid models for consensus")
    
    predictions = np.array(predictions)
    
    # Calculate consensus (majority vote)
    consensus = np.apply_along_axis(
        lambda x: np.bincount(x + 1).argmax() - 1,  # +1 to handle negative labels
        axis=0,
        arr=predictions.astype(int) + 1
    )
    
    # Calculate agreement percentage
    agreement = np.mean(predictions == consensus, axis=0)
    
    # Set to neutral (0) where agreement is below threshold
    consensus[agreement < consensus_threshold] = 0
    
    return consensus


def filter_models_by_breach_rate(models: List[Dict[str, Any]],
                                  max_breach_rate: float = 0.05) -> List[Dict[str, Any]]:
    """Filter models by risk breach rate."""
    filtered = []
    
    for model in models:
        breach_rate = model.get('breach_rate', 0)
        if breach_rate <= max_breach_rate:
            filtered.append(model)
        else:
            logger.warning(f"Model {model.get('name', 'unknown')} excluded due to high breach rate: {breach_rate:.2%}")
    
    return filtered


def rank_models(models: List[Dict[str, Any]], 
                metric: str = 'sharpe_ratio') -> List[Dict[str, Any]]:
    """Rank models by a specific metric."""
    return sorted(models, key=lambda x: x.get(metric, 0), reverse=True)
