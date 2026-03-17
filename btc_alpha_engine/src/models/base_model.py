"""Base model interface for BTC Alpha Engine."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime

from ..common.logging import get_logger


class BaseModel(ABC):
    """Base class for all models."""
    
    def __init__(self, model_id: str, horizon: int, params: Dict[str, Any] = None):
        self.model_id = model_id
        self.horizon = horizon
        self.params = params or {}
        self.model = None
        self.is_trained = False
        self.logger = get_logger(__name__)
        self.training_date = None
        self.feature_names = []
    
    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model."""
        pass
    
    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        pass
    
    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict probabilities."""
        pass
    
    def get_feature_importance(self) -> Optional[pd.Series]:
        """Get feature importance if available."""
        return None
    
    def get_params(self) -> Dict[str, Any]:
        """Get model parameters."""
        return self.params
    
    def set_params(self, params: Dict[str, Any]) -> None:
        """Set model parameters."""
        self.params = params
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get model metadata."""
        return {
            "model_id": self.model_id,
            "horizon": self.horizon,
            "params": self.params,
            "is_trained": self.is_trained,
            "training_date": self.training_date,
            "feature_names": self.feature_names,
        }
