#!/usr/bin/env python3
"""Baseline models for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional, Tuple
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler

from src.common.log_config import get_logger

logger = get_logger(__name__)

# Try to import LightGBM, fallback to sklearn if not available
try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    logger.warning("LightGBM not available, using RandomForest as fallback")
    LIGHTGBM_AVAILABLE = False


class BaseModel:
    """Base class for all models."""
    
    def __init__(self, model_name: str, model_type: str, horizon: int):
        self.model_name = model_name
        self.model_type = model_type
        self.horizon = horizon
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = []
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        raise NotImplementedError
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        raise NotImplementedError
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        raise NotImplementedError
    
    def save(self, path: str) -> None:
        """Save model to disk."""
        raise NotImplementedError
    
    def load(self, path: str) -> None:
        """Load model from disk."""
        raise NotImplementedError


class LogisticRegressionModel(BaseModel):
    """Logistic Regression with Elastic Net regularization."""
    
    def __init__(self, horizon: int, **kwargs):
        super().__init__("logistic_regression", "sklearn", horizon)
        
        self.model = LogisticRegression(
            penalty='elasticnet',
            solver='saga',
            l1_ratio=kwargs.get('l1_ratio', 0.5),
            max_iter=kwargs.get('max_iter', 1000),
            random_state=kwargs.get('random_state', 42),
            multi_class='multinomial',
            C=kwargs.get('C', 1.0)
        )
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        logger.info(f"Training Logistic Regression for horizon {self.horizon}h")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model.fit(X_scaled, y)
        self.is_trained = True
        
        logger.info(f"Logistic Regression training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)
    
    def save(self, path: str) -> None:
        """Save model to disk."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler,
                'feature_names': self.feature_names,
                'is_trained': self.is_trained
            }, f)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str) -> None:
        """Load model from disk."""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.scaler = data['scaler']
            self.feature_names = data['feature_names']
            self.is_trained = data['is_trained']
        logger.info(f"Model loaded from {path}")


class RandomForestModel(BaseModel):
    """Random Forest classifier."""
    
    def __init__(self, horizon: int, **kwargs):
        super().__init__("random_forest", "sklearn", horizon)
        
        self.model = RandomForestClassifier(
            n_estimators=kwargs.get('n_estimators', 100),
            max_depth=kwargs.get('max_depth', 10),
            min_samples_split=kwargs.get('min_samples_split', 5),
            min_samples_leaf=kwargs.get('min_samples_leaf', 2),
            random_state=kwargs.get('random_state', 42),
            n_jobs=kwargs.get('n_jobs', -1)
        )
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        logger.info(f"Training Random Forest for horizon {self.horizon}h")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model.fit(X_scaled, y)
        self.is_trained = True
        
        logger.info(f"Random Forest training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        importance = self.model.feature_importances_
        return dict(zip(self.feature_names, importance))
    
    def save(self, path: str) -> None:
        """Save model to disk."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler,
                'feature_names': self.feature_names,
                'is_trained': self.is_trained
            }, f)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str) -> None:
        """Load model from disk."""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.scaler = data['scaler']
            self.feature_names = data['feature_names']
            self.is_trained = data['is_trained']
        logger.info(f"Model loaded from {path}")


class LightGBMModel(BaseModel):
    """LightGBM classifier."""
    
    def __init__(self, horizon: int, **kwargs):
        super().__init__("lightgbm", "lightgbm", horizon)
        
        if not LIGHTGBM_AVAILABLE:
            logger.warning("LightGBM not available, using RandomForest instead")
            self.model = RandomForestClassifier(
                n_estimators=100,
                random_state=42
            )
            self.model_type = "sklearn_fallback"
        else:
            self.model = LGBMClassifier(
                objective='multiclass',
                num_class=3,
                metric='multi_logloss',
                boosting_type='gbdt',
                num_leaves=kwargs.get('num_leaves', 31),
                learning_rate=kwargs.get('learning_rate', 0.05),
                feature_fraction=kwargs.get('feature_fraction', 0.9),
                bagging_fraction=kwargs.get('bagging_fraction', 0.8),
                bagging_freq=kwargs.get('bagging_freq', 5),
                random_state=kwargs.get('random_state', 42),
                verbose=-1
            )
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Train the model."""
        logger.info(f"Training LightGBM for horizon {self.horizon}h")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model.fit(X_scaled, y)
        self.is_trained = True
        
        logger.info(f"LightGBM training complete")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Make probability predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance."""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        if self.model_type == "lightgbm":
            importance = self.model.feature_importances_
        else:
            importance = self.model.feature_importances_
        
        return dict(zip(self.feature_names, importance))
    
    def save(self, path: str) -> None:
        """Save model to disk."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler,
                'feature_names': self.feature_names,
                'is_trained': self.is_trained,
                'model_type': self.model_type
            }, f)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str) -> None:
        """Load model from disk."""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.scaler = data['scaler']
            self.feature_names = data['feature_names']
            self.is_trained = data['is_trained']
            self.model_type = data.get('model_type', 'lightgbm')
        logger.info(f"Model loaded from {path}")


def create_model(model_type: str, horizon: int, **kwargs) -> BaseModel:
    """Factory function to create models."""
    if model_type == "logistic_regression":
        return LogisticRegressionModel(horizon, **kwargs)
    elif model_type == "random_forest":
        return RandomForestModel(horizon, **kwargs)
    elif model_type == "lightgbm":
        return LightGBMModel(horizon, **kwargs)
    else:
        raise ValueError(f"Unknown model type: {model_type}")
