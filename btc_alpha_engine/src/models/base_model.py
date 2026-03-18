"""Base model interface for BTC Alpha Engine."""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class BaseModel(ABC):
    """Abstract base class for all models."""
    
    def __init__(self, model_name: str, horizon: int, **kwargs):
        self.model_name = model_name
        self.horizon = horizon
        self.params = kwargs
        self.model = None
        self.is_trained = False
        self.feature_names: List[str] = []
        
        logger.info(
            "Initialized model",
            model_name=model_name,
            horizon=horizon,
            params=kwargs,
        )
    
    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model.
        
        Args:
            X: Feature matrix
            y: Target vector
        """
        pass
    
    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of predictions
        """
        pass
    
    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Make probability predictions.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of probability predictions
        """
        pass
    
    def set_feature_names(self, feature_names: List[str]) -> None:
        """Set feature names for the model.
        
        Args:
            feature_names: List of feature column names
        """
        self.feature_names = feature_names
        logger.info("Set feature names", count=len(feature_names))
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance if available.
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        return {}
    
    def save(self, path: str) -> None:
        """Save model to disk.
        
        Args:
            path: Path to save model
        """
        import pickle
        
        with open(path, "wb") as f:
            pickle.dump({
                "model": self.model,
                "model_name": self.model_name,
                "horizon": self.horizon,
                "params": self.params,
                "feature_names": self.feature_names,
                "is_trained": self.is_trained,
            }, f)
        
        logger.info("Saved model", path=path)
    
    def load(self, path: str) -> None:
        """Load model from disk.
        
        Args:
            path: Path to load model from
        """
        import pickle
        
        with open(path, "rb") as f:
            data = pickle.load(f)
        
        self.model = data["model"]
        self.model_name = data["model_name"]
        self.horizon = data["horizon"]
        self.params = data["params"]
        self.feature_names = data["feature_names"]
        self.is_trained = data["is_trained"]
        
        logger.info("Loaded model", path=path, model_name=self.model_name)