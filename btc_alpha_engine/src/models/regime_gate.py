"""Regime gate model for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.naive_bayes import GaussianNB

from src.common.logging import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


class RegimeGateModel(BaseModel):
    """Regime detection model for gating predictions."""
    
    def __init__(self, model_name: str = "regime_gate", **kwargs):
        default_params = {
            "var_smoothing": 1e-9,
        }
        default_params.update(kwargs)
        
        super().__init__(model_name, horizon=1, **default_params)
        
        self.model = GaussianNB(**self.params)
        self.regime_labels = ["trend_up", "trend_down", "mean_revert", "volatile", "calm"]
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the regime detection model.
        
        Args:
            X: Feature matrix with regime indicators
            y: Regime labels
        """
        logger.info(
            "Training regime gate model",
            samples=len(X),
            features=X.shape[1],
        )
        
        self.set_feature_names(list(X.columns))
        
        self.model.fit(X, y)
        self.is_trained = True
        
        logger.info(
            "Trained regime gate model",
            classes=list(self.model.classes_),
        )
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Predict regime."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict regime probabilities."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict_proba(X)
    
    def should_trade(
        self,
        X: pd.DataFrame,
        allowed_regimes: List[str] = None,
    ) -> np.ndarray:
        """Determine if trading should be allowed based on regime.
        
        Args:
            X: Feature matrix
            allowed_regimes: List of regimes where trading is allowed
            
        Returns:
            Boolean array indicating if trading is allowed
        """
        if not self.is_trained:
            # Default to allowing all trades if model not trained
            return np.ones(len(X), dtype=bool)
        
        if allowed_regimes is None:
            # Default: allow trading in trend and calm regimes
            allowed_regimes = ["trend_up", "trend_down", "calm"]
        
        predicted_regimes = self.predict(X)
        
        return np.array([r in allowed_regimes for r in predicted_regimes])
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance (variance per feature per class)."""
        if not self.is_trained:
            return {}
        
        # Use variance as importance
        importance = np.var(self.model.theta_, axis=0)
        
        return dict(zip(self.feature_names, importance))