"""Base model interface for BTC Alpha Engine."""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
import pickle
import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class BaseModel(ABC):
    """Abstract base class for all models in the system."""
    
    def __init__(self, model_name: str, horizon: int, **kwargs):
        self.model_name = model_name
        self.horizon = horizon
        self.model = None
        self.is_trained = False
        self.feature_names: List[str] = []
        self.hyperparameters = kwargs
        self.metrics: Dict[str, float] = {}
    
    @abstractmethod
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model.
        
        Args:
            X: Feature matrix
            y: Target vector
        """
        pass
    
    @abstractmethod
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions.
        
        Args:
            X: Feature matrix
            
        Returns:
            Predictions
        """
        pass
    
    @abstractmethod
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions.
        
        Args:
            X: Feature matrix
            
        Returns:
            Probability predictions
        """
        pass
    
    def set_feature_names(self, feature_names: List[str]) -> None:
        """Set feature names for the model.
        
        Args:
            feature_names: List of feature names
        """
        self.feature_names = feature_names
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance if available.
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        return None
    
    def save(self, path: str) -> None:
        """Save model to disk.
        
        Args:
            path: Path to save model
        """
        save_path = Path(path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save model object
        model_data = {
            "model": self.model,
            "model_name": self.model_name,
            "horizon": self.horizon,
            "feature_names": self.feature_names,
            "hyperparameters": self.hyperparameters,
            "metrics": self.metrics,
            "is_trained": self.is_trained
        }
        
        with open(save_path, "wb") as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {save_path}")
    
    def load(self, path: str) -> None:
        """Load model from disk.
        
        Args:
            path: Path to load model from
        """
        load_path = Path(path)
        
        with open(load_path, "rb") as f:
            model_data = pickle.load(f)
        
        self.model = model_data["model"]
        self.model_name = model_data["model_name"]
        self.horizon = model_data["horizon"]
        self.feature_names = model_data["feature_names"]
        self.hyperparameters = model_data["hyperparameters"]
        self.metrics = model_data["metrics"]
        self.is_trained = model_data["is_trained"]
        
        logger.info(f"Model loaded from {load_path}")
    
    def get_params(self) -> Dict[str, Any]:
        """Get model parameters.
        
        Returns:
            Dictionary of model parameters
        """
        return {
            "model_name": self.model_name,
            "horizon": self.horizon,
            "hyperparameters": self.hyperparameters,
            "is_trained": self.is_trained,
            "metrics": self.metrics
        }
    
    def set_params(self, **params) -> None:
        """Set model parameters.
        
        Args:
            **params: Parameters to set
        """
        for key, value in params.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                self.hyperparameters[key] = value