"""Scikit-learn model implementations for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV

from src.common.logging import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


class LogisticRegressionModel(BaseModel):
    """Logistic regression with elastic net regularization."""
    
    def __init__(self, model_name: str, horizon: int, **kwargs):
        # Default parameters
        default_params = {
            "penalty": "elasticnet",
            "solver": "saga",
            "l1_ratio": 0.5,
            "max_iter": 1000,
            "random_state": 42,
            "C": 1.0,
            "class_weight": "balanced",
        }
        default_params.update(kwargs)
        
        super().__init__(model_name, horizon, **default_params)
        
        self.model = LogisticRegression(**self.params)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model."""
        logger.info(
            "Training logistic regression",
            samples=len(X),
            features=X.shape[1],
        )
        
        self.set_feature_names(list(X.columns))
        
        # Handle class imbalance
        self.model.fit(X, y)
        self.is_trained = True
        
        logger.info(
            "Trained logistic regression",
            classes=list(self.model.classes_),
        )
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance (coefficients)."""
        if not self.is_trained:
            return {}
        
        # Use absolute coefficients as importance
        importance = np.abs(self.model.coef_[0])
        
        return dict(zip(self.feature_names, importance))


class RandomForestModel(BaseModel):
    """Random forest classifier."""
    
    def __init__(self, model_name: str, horizon: int, **kwargs):
        # Default parameters
        default_params = {
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_split": 5,
            "min_samples_leaf": 2,
            "random_state": 42,
            "class_weight": "balanced",
            "n_jobs": -1,
        }
        default_params.update(kwargs)
        
        super().__init__(model_name, horizon, **default_params)
        
        self.model = RandomForestClassifier(**self.params)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model."""
        logger.info(
            "Training random forest",
            samples=len(X),
            features=X.shape[1],
            n_estimators=self.params["n_estimators"],
        )
        
        self.set_feature_names(list(X.columns))
        
        self.model.fit(X, y)
        self.is_trained = True
        
        logger.info(
            "Trained random forest",
            classes=list(self.model.classes_),
        )
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        return self.model.predict(X)
    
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