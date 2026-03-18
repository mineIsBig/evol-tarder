"""Ensemble methods for BTC Alpha Engine."""
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger
from src.portfolio.signal_schema import Signal

logger = get_logger(__name__)


class Ensemble:
    """Ensemble multiple model predictions."""
    
    def __init__(self, method: str = "weighted_average"):
        self.method = method
        self.model_weights: Dict[str, float] = {}
    
    def set_weights(self, weights: Dict[str, float]) -> None:
        """Set model weights for weighted ensemble.
        
        Args:
            weights: Dictionary mapping model names to weights
        """
        self.model_weights = weights
        
        # Normalize weights
        total = sum(weights.values())
        if total > 0:
            self.model_weights = {k: v / total for k, v in weights.items()}
        
        logger.info("Set ensemble weights", weights=self.model_weights)
    
    def calculate_sharpe_weights(
        self,
        model_performances: Dict[str, Dict],
    ) -> Dict[str, float]:
        """Calculate weights based on recent Sharpe ratios.
        
        Args:
            model_performances: Dictionary of model performance metrics
            
        Returns:
            Dictionary of weights
        """
        weights = {}
        
        for model_name, metrics in model_performances.items():
            sharpe = metrics.get("sharpe", 0)
            # Use max(0, sharpe) to avoid negative weights
            weights[model_name] = max(0, sharpe)
        
        # Normalize
        total = sum(weights.values())
        if total > 0:
            weights = {k: v / total for k, v in weights.items()}
        else:
            # Equal weights if all Sharpe ratios are negative
            n_models = len(model_performances)
            weights = {k: 1.0 / n_models for k in model_performances.keys()}
        
        return weights
    
    def combine_predictions(
        self,
        predictions: List[Signal],
        calibration_scores: Optional[Dict[str, float]] = None,
    ) -> Optional[Signal]:
        """Combine multiple predictions into ensemble prediction.
        
        Args:
            predictions: List of signals from different models
            calibration_scores: Optional calibration scores for each model
            
        Returns:
            Ensemble signal or None
        """
        if not predictions:
            return None
        
        if len(predictions) == 1:
            return predictions[0]
        
        # Group by horizon
        by_horizon: Dict[int, List[Signal]] = {}
        for pred in predictions:
            if pred.horizon not in by_horizon:
                by_horizon[pred.horizon] = []
            by_horizon[pred.horizon].append(pred)
        
        # Combine for each horizon
        ensemble_signals = []
        
        for horizon, horizon_preds in by_horizon.items():
            # Calculate weighted average of sides
            weighted_side = 0
            total_weight = 0
            
            for pred in horizon_preds:
                # Weight by confidence and model weight
                weight = pred.confidence
                if pred.model_name in self.model_weights:
                    weight *= self.model_weights[pred.model_name]
                
                # Apply calibration if available
                if calibration_scores and pred.model_name in calibration_scores:
                    weight *= calibration_scores[pred.model_name]
                
                weighted_side += pred.side * weight * pred.probability
                total_weight += weight
            
            if total_weight == 0:
                continue
            
            # Normalize
            ensemble_side = weighted_side / total_weight
            
            # Convert to discrete signal
            if ensemble_side > 0.2:
                side = 1
            elif ensemble_side < -0.2:
                side = -1
            else:
                side = 0
            
            # Calculate ensemble confidence
            avg_confidence = np.mean([p.confidence for p in horizon_preds])
            
            ensemble_signals.append(Signal(
                timestamp=horizon_preds[0].timestamp,
                symbol=horizon_preds[0].symbol,
                horizon=horizon,
                side=side,
                probability=abs(ensemble_side),
                confidence=avg_confidence,
                model_name="ensemble",
                metadata={
                    "n_models": len(horizon_preds),
                    "weighted_side": ensemble_side,
                    "model_names": [p.model_name for p in horizon_preds],
                },
            ))
        
        # Return signal with highest confidence
        if ensemble_signals:
            return max(ensemble_signals, key=lambda x: x.confidence)
        
        return None