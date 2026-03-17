"""LightGBM models for BTC Alpha Engine."""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import lightgbm as lgb

from .base_model import BaseModel
from ..common.logging import get_logger


class LightGBMModel(BaseModel):
    """LightGBM gradient boosting model."""
    
    def __init__(self, model_id: str, horizon: int, params: Dict[str, Any] = None):
        super().__init__(model_id, horizon, params)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the LightGBM model."""
        self.feature_names = list(X.columns)
        
        # Convert target to binary for classification
        y_binary = (y > 0).astype(int)
        
        # Create LightGBM dataset
        train_data = lgb.Dataset(X, label=y_binary)
        
        # Set default parameters if not provided
        default_params = {
            "objective": "binary",
            "metric": "binary_logloss",
            "boosting_type": "gbdt",
            "num_leaves": 31,
            "learning_rate": 0.05,
            "feature_fraction": 0.9,
            "bagging_fraction": 0.8,
            "bagging_freq": 5,
            "verbose": -1,
        }
        
        # Merge with user params
        params = {**default_params, **self.params}
        
        # Train model
        self.model = lgb.train(
            params,
            train_data,
            num_boost_round=100,
        )
        
        self.is_trained = True
        self.training_date = pd.Timestamp.now()
        
        self.logger.info(f"Trained LightGBM model {self.model_id} for horizon {self.horizon}")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        predictions = self.model.predict(X)
        # Convert probabilities to binary predictions
        return (predictions > 0.5).astype(int)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict probabilities."""
        if not self.is_trained:
            raise ValueError("Model not trained")
            
        predictions = self.model.predict(X)
        # Return probabilities for both classes
        proba = np.column_stack([1 - predictions, predictions])
        return proba
    
    def get_feature_importance(self) -> Optional[pd.Series]:
        """Get feature importance."""
        if not self.is_trained:
            return None
            
        importance = self.model.feature_importance()
        return pd.Series(importance, index=self.feature_names).sort_values(ascending=False)
