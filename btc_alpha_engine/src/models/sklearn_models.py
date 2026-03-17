"""Scikit-learn models for BTC Alpha Engine."""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler

from .base_model import BaseModel
from ..common.logging import get_logger


class LogisticRegressionModel(BaseModel):
    """Logistic regression model with calibration."""
    
    def __init__(self, model_id: str, horizon: int, params: Dict[str, Any] = None):
        super().__init__(model_id, horizon, params)
        self.scaler = StandardScaler()
        self.calibrated_model = None
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the logistic regression model."""
        self.feature_names = list(X.columns)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Create model
        self.model = LogisticRegression(**self.params)
        
        # Fit model
        self.model.fit(X_scaled, y)
        
        # Calibrate probabilities
        self.calibrated_model = CalibratedClassifierCV(self.model, cv=3)
        self.calibrated_model.fit(X_scaled, y)
        
        self.is_trained = True
        self.training_date = pd.Timestamp.now()
        
        self.logger.info(f"Trained LogisticRegression model {self.model_id} for horizon {self.horizon}")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        X_scaled = self.scaler.transform(X)
        return self.calibrated_model.predict(X_scaled)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict probabilities."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        X_scaled = self.scaler.transform(X)
        return self.calibrated_model.predict_proba(X_scaled)
    
    def get_feature_importance(self) -> Optional[pd.Series]:
        """Get feature importance."""
        if not self.is_trained:
            return None
            
        importance = np.abs(self.model.coef_[0])
        return pd.Series(importance, index=self.feature_names).sort_values(ascending=False)


class RandomForestModel(BaseModel):
    """Random forest model."""
    
    def __init__(self, model_id: str, horizon: int, params: Dict[str, Any] = None):
        super().__init__(model_id, horizon, params)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the random forest model."""
        self.feature_names = list(X.columns)
        
        # Create model
        self.model = RandomForestClassifier(**self.params)
        
        # Fit model
        self.model.fit(X, y)
        
        self.is_trained = True
        self.training_date = pd.Timestamp.now()
        
        self.logger.info(f"Trained RandomForest model {self.model_id} for horizon {self.horizon}")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict probabilities."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        return self.model.predict_proba(X)
    
    def get_feature_importance(self) -> Optional[pd.Series]:
        """Get feature importance."""
        if not self.is_trained:
            return None
            
        importance = self.model.feature_importances_
        return pd.Series(importance, index=self.feature_names).sort_values(ascending=False)
