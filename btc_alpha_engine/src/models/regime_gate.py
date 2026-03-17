"""Regime gate model for BTC Alpha Engine."""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import StandardScaler

from .base_model import BaseModel
from ..common.logging import get_logger


class RegimeGateModel(BaseModel):
    """Model that gates predictions based on market regime."""
    
    def __init__(self, model_id: str, horizon: int, params: Dict[str, Any] = None):
        super().__init__(model_id, horizon, params)
        self.scaler = StandardScaler()
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the regime gate model."""
        self.feature_names = list(X.columns)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Create model
        self.model = GaussianNB(**self.params)
        
        # Fit model
        self.model.fit(X_scaled, y)
        
        self.is_trained = True
        self.training_date = pd.Timestamp.now()
        
        self.logger.info(f"Trained RegimeGate model {self.model_id} for horizon {self.horizon}")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict probabilities."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)
    
    def get_feature_importance(self) -> Optional[pd.Series]:
        """Get feature importance (not available for Naive Bayes)."""
        return None
