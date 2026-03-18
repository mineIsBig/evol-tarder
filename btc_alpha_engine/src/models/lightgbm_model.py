"""LightGBM model implementation for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    LGBMClassifier = None

from src.common.logging import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


class LightGBMModel(BaseModel):
    """LightGBM classifier with optional fallback to sklearn."""
    
    def __init__(self, model_name: str, horizon: int, **kwargs):
        if not LIGHTGBM_AVAILABLE:
            logger.warning("LightGBM not available, will use fallback")
            from sklearn.ensemble import GradientBoostingClassifier
            self._fallback_class = GradientBoostingClassifier
        
        # Default parameters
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
        }
        default_params.update(kwargs)
        
        super().__init__(model_name, horizon, **default_params)
        
        if LIGHTGBM_AVAILABLE:
            self.model = LGBMClassifier(**self.params)
        else:
            # Fallback to sklearn GradientBoosting
            fallback_params = {
                "n_estimators": 100,
                "max_depth": 5,
                "learning_rate": 0.1,
                "random_state": 42,
            }
            self.model = self._fallback_class(**fallback_params)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model."""
        logger.info(
            "Training LightGBM model" if LIGHTGBM_AVAILABLE else "Training fallback GBM model",
            samples=len(X),
            features=X.shape[1],
        )
        
        self.set_feature_names(list(X.columns))
        
        # LightGBM expects classes starting from 0
        # Convert -1, 0, 1 to 0, 1, 2
        y_mapped = y + 1
        
        self.model.fit(X, y_mapped)
        self.is_trained = True
        
        logger.info(
            "Trained LightGBM model" if LIGHTGBM_AVAILABLE else "Trained fallback GBM model",
            classes=list(self.model.classes_),
        )
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        predictions = self.model.predict(X)
        # Convert back from 0, 1, 2 to -1, 0, 1
        return predictions - 1
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance."""
        if not self.is_trained:
            return {}
        
        importance = self.model.feature_importances_
        
        return dict(zip(self.feature_names, importance))