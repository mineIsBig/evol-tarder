"""Scikit-learn models for BTC Alpha Engine."""
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV

from src.models.base_model import BaseModel
from src.common.logging import get_logger

logger = get_logger(__name__)


class LogisticRegressionModel(BaseModel):
    """Logistic regression model with elastic net regularization."""
    
    def __init__(self, horizon: int, **kwargs):
        default_params = {
            "penalty": "elasticnet",
            "solver": "saga",
            "l1_ratio": 0.5,
            "max_iter": 1000,
            "random_state": 42,
            "C": 1.0,
            "class_weight": "balanced"
        }
        default_params.update(kwargs)
        
        super().__init__("logistic_regression", horizon, **default_params)
        self.model = LogisticRegression(**self.hyperparameters)
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model.""" 
        logger.info(f"Training logistic regression model for horizon {self.horizon}h")
        self.model.fit(X, y)
        self.is_trained = True
        logger.info("Training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance (coefficients)."""
        if not self.is_trained or not self.feature_names:
            return None
        
        # For multiclass, take mean absolute coefficient across classes
        coef = np.abs(self.model.coef_).mean(axis=0)
        return dict(zip(self.feature_names, coef))


class RandomForestModel(BaseModel):
    """Random forest classifier."""
    
    def __init__(self, horizon: int, **kwargs):
        default_params = {
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_split": 5,
            "min_samples_leaf": 2,
            "random_state": 42,
            "class_weight": "balanced",
            "n_jobs": -1
        }
        default_params.update(kwargs)
        
        super().__init__("random_forest", horizon, **default_params)
        self.model = RandomForestClassifier(**self.hyperparameters)
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        logger.info(f"Training random forest model for horizon {self.horizon}h")
        self.model.fit(X, y)
        self.is_trained = True
        logger.info("Training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance."""
        if not self.is_trained or not self.feature_names:
            return None
        
        return dict(zip(self.feature_names, self.model.feature_importances_))


class CalibratedModel(BaseModel):
    """Probability-calibrated wrapper for any model."""
    
    def __init__(self, base_model: BaseModel, method: str = "isotonic", **kwargs):
        self.base_model = base_model
        self.method = method
        super().__init__(
            f"{base_model.model_name}_calibrated",
            base_model.horizon,
            **kwargs
        )
        self.calibrated_model = None
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the calibrated model."""
        logger.info(f"Training calibrated model for horizon {self.horizon}h")
        
        # First train base model
        if not self.base_model.is_trained:
            self.base_model.fit(X, y)
        
        # Then calibrate
        self.calibrated_model = CalibratedClassifierCV(
            self.base_model.model,
            method=self.method,
            cv=5
        )
        self.calibrated_model.fit(X, y)
        self.is_trained = True
        logger.info("Calibration complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.calibrated_model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make calibrated probability predictions."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        return self.calibrated_model.predict_proba(X)