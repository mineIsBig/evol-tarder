"""LightGBM models for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    LGBMClassifier = None

from src.models.base_model import BaseModel
from src.common.logging import get_logger

logger = get_logger(__name__)


class LightGBMModel(BaseModel):
    """LightGBM gradient boosting classifier."""
    
    def __init__(self, horizon: int, **kwargs):
        if not LIGHTGBM_AVAILABLE:
            raise ImportError("LightGBM is not installed. Install with: pip install lightgbm")
        
        default_params = {
            "objective": "multiclass",
            "num_class": 3,
            "metric": "multi_logloss",
            "boosting_type": "gbdt",
            "num_leaves": 31,
            "learning_rate": 0.05,
            "feature_fraction": 0.9,
            "bagging_fraction": 0.8,
            "bagging_freq": 5,
            "verbose": -1,
            "random_state": 42,
            "n_estimators": 100,
            "max_depth": -1,
            "min_child_samples": 20,
            "class_weight": "balanced"
        }
        default_params.update(kwargs)
        
        super().__init__("lightgbm", horizon, **default_params)
        self.model = LGBMClassifier(**self.hyperparameters)
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        logger.info(f"Training LightGBM model for horizon {self.horizon}h")
        
        # Convert labels to 0, 1, 2 for LightGBM
        y_mapped = y + 1  # -1 -> 0, 0 -> 1, 1 -> 2
        
        self.model.fit(X, y_mapped)
        self.is_trained = True
        logger.info("Training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        
        y_pred = self.model.predict(X)
        return y_pred - 1  # Convert back to -1, 0, 1
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance."""
        if not self.is_trained or not self.feature_names:
            return None
        
        importance = self.model.feature_importances_
        return dict(zip(self.feature_names, importance))
    
    def get_feature_importance_gain(self) -> Optional[Dict[str, float]]:
        """Get feature importance by gain."""
        if not self.is_trained or not self.feature_names:
            return None
        
        importance = self.model.booster_.feature_importance(importance_type="gain")
        return dict(zip(self.feature_names, importance))


class LightGBMRegimeGate(BaseModel):
    """LightGBM model for regime detection/gating."""
    
    def __init__(self, horizon: int, **kwargs):
        if not LIGHTGBM_AVAILABLE:
            raise ImportError("LightGBM is not installed. Install with: pip install lightgbm")
        
        default_params = {
            "objective": "multiclass",
            "num_class": 4,  # trend_up, trend_down, mean_revert, neutral
            "metric": "multi_logloss",
            "boosting_type": "gbdt",
            "num_leaves": 20,
            "learning_rate": 0.05,
            "feature_fraction": 0.8,
            "bagging_fraction": 0.8,
            "bagging_freq": 5,
            "verbose": -1,
            "random_state": 42,
            "n_estimators": 50
        }
        default_params.update(kwargs)
        
        super().__init__("lightgbm_regime_gate", horizon, **default_params)
        self.model = LGBMClassifier(**self.hyperparameters)
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the regime gate model."""
        logger.info(f"Training LightGBM regime gate for horizon {self.horizon}h")
        self.model.fit(X, y)
        self.is_trained = True
        logger.info("Training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict regime."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict regime probabilities."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict_proba(X)
    
    def should_trade(self, X: np.ndarray, regime: str) -> np.ndarray:
        """Determine if trading should occur based on regime.
        
        Args:
            X: Feature matrix
            regime: Target regime for trading
            
        Returns:
            Boolean array indicating whether to trade
        """
        predicted_regime = self.predict(X)
        return predicted_regime == regime