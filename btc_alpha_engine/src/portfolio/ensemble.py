"""Ensemble methods for BTC Alpha Engine.

Combines predictions from multiple models.
"""
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd

from src.common.logging import get_logger
from src.portfolio.signal_schema import Signal

logger = get_logger(__name__)


class EnsembleMethod:
    """Base class for ensemble methods."""
    
    def combine(self, predictions: np.ndarray, weights: Optional[np.ndarray] = None) -> Tuple[int, float]:
        """Combine predictions from multiple models.
        
        Args:
            predictions: Array of predictions (-1, 0, 1)
            weights: Optional array of model weights
            
        Returns:
            Tuple of (consensus_prediction, confidence)
        """
        raise NotImplementedError


class MajorityVoteEnsemble(EnsembleMethod):
    """Majority vote ensemble."""
    
    def combine(self, predictions: np.ndarray, weights: Optional[np.ndarray] = None) -> Tuple[int, float]:
        """Combine using majority vote."""
        if weights is None:
            weights = np.ones(len(predictions))
        
        # Weighted votes for each class
        votes = {-1: 0, 0: 0, 1: 0}
        for pred, weight in zip(predictions, weights):
            votes[pred] += weight
        
        # Get majority
        consensus = max(votes, key=votes.get)
        total_votes = sum(votes.values())
        confidence = votes[consensus] / total_votes if total_votes > 0 else 0
        
        return consensus, confidence


class WeightedAverageEnsemble(EnsembleMethod):
    """Weighted average of predictions."""
    
    def combine(self, predictions: np.ndarray, weights: Optional[np.ndarray] = None) -> Tuple[int, float]:
        """Combine using weighted average."""
        if weights is None:
            weights = np.ones(len(predictions))
        
        # Weighted average
        weighted_avg = np.average(predictions, weights=weights)
        
        # Convert to discrete prediction
        if weighted_avg > 0.2:
            consensus = 1
        elif weighted_avg < -0.2:
            consensus = -1
        else:
            consensus = 0
        
        # Confidence based on magnitude
        confidence = min(abs(weighted_avg), 1.0)
        
        return consensus, confidence


class ProbabilityEnsemble(EnsembleMethod):
    """Ensemble based on probability predictions."""
    
    def combine(self, probabilities: np.ndarray, weights: Optional[np.ndarray] = None) -> Tuple[int, float]:
        """Combine using probability averaging.
        
        Args:
            probabilities: Array of probability vectors (n_models x n_classes)
            weights: Optional array of model weights
            
        Returns:
            Tuple of (consensus_prediction, confidence)
        """
        if weights is None:
            weights = np.ones(probabilities.shape[0])
        
        # Weighted average of probabilities
        avg_probs = np.average(probabilities, axis=0, weights=weights)
        
        # Get consensus (class with highest probability)
        consensus_idx = np.argmax(avg_probs)
        confidence = avg_probs[consensus_idx]
        
        # Map index to label (-1, 0, 1)
        label_map = {0: -1, 1: 0, 2: 1}
        consensus = label_map[consensus_idx]
        
        return consensus, confidence


class ModelEnsemble:
    """Ensemble of multiple models."""
    
    def __init__(self, method: str = "majority_vote"):
        self.method = method
        
        if method == "majority_vote":
            self.ensemble = MajorityVoteEnsemble()
        elif method == "weighted_average":
            self.ensemble = WeightedAverageEnsemble()
        elif method == "probability":
            self.ensemble = ProbabilityEnsemble()
        else:
            raise ValueError(f"Unknown ensemble method: {method}")
        
        self.model_weights: Dict[str, float] = {}
    
    def set_model_weights(self, weights: Dict[str, float]) -> None:
        """Set weights for each model.
        
        Args:
            weights: Dictionary mapping model names to weights
        """
        self.model_weights = weights
    
    def combine_signals(self, signals: List[Signal]) -> Tuple[int, float, Dict]:
        """Combine multiple signals into consensus.
        
        Args:
            signals: List of signals from different models
            
        Returns:
            Tuple of (consensus_side, confidence, metadata)
        """
        if not signals:
            return 0, 0.0, {}
        
        predictions = np.array([s.side for s in signals])
        
        # Get weights for each signal
        weights = np.array([
            self.model_weights.get(s.model_name, 1.0)
            for s in signals
        ])
        
        # Normalize weights
        weights = weights / weights.sum()
        
        # Combine
        consensus, confidence = self.ensemble.combine(predictions, weights)
        
        # Calculate agreement score
        agreement = np.mean(predictions == consensus)
        
        metadata = {
            "participating_models": len(signals),
            "agreement_score": agreement,
            "individual_predictions": {s.model_name: s.side for s in signals}
        }
        
        return consensus, confidence, metadata
    
    def combine_probabilities(self, 
                              model_probs: Dict[str, np.ndarray],
                              model_names: List[str]) -> Tuple[int, float]:
        """Combine probability predictions from multiple models.
        
        Args:
            model_probs: Dictionary mapping model names to probability arrays
            model_names: List of model names in order
            
        Returns:
            Tuple of (consensus_prediction, confidence)
        """
        probabilities = np.array([model_probs[name] for name in model_names])
        
        weights = np.array([
            self.model_weights.get(name, 1.0)
            for name in model_names
        ])
        weights = weights / weights.sum()
        
        return self.ensemble.combine(probabilities, weights)