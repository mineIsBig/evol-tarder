"""Model scoring for BTC Alpha Engine."""

import pandas as pd
import numpy as np
from typing import Dict, Any
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from ..common.logging import get_logger


class ModelScorer:
    """Score model performance with risk-adjusted metrics."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def calculate_sharpe_ratio(
        self, 
        returns: pd.Series, 
        risk_free_rate: float = 0.0
    ) -> float:
        """Calculate Sharpe ratio."""
        if len(returns) == 0 or returns.std() == 0:
            return 0.0
        
        excess_returns = returns - risk_free_rate
        sharpe = excess_returns.mean() / excess_returns.std()
        
        # Annualize (assuming hourly returns)
        return sharpe * np.sqrt(24 * 365)
    
    def calculate_sortino_ratio(
        self, 
        returns: pd.Series, 
        risk_free_rate: float = 0.0
    ) -> float:
        """Calculate Sortino ratio."""
        if len(returns) == 0:
            return 0.0
        
        excess_returns = returns - risk_free_rate
        negative_returns = excess_returns[excess_returns < 0]
        
        if len(negative_returns) == 0:
            return np.inf
        
        downside_deviation = negative_returns.std()
        
        if downside_deviation == 0:
            return 0.0
        
        sortino = excess_returns.mean() / downside_deviation
        
        # Annualize
        return sortino * np.sqrt(24 * 365)
    
    def calculate_max_drawdown(self, equity_curve: pd.Series) -> float:
        """Calculate maximum drawdown."""
        if len(equity_curve) == 0:
            return 0.0
        
        cumulative = (1 + equity_curve).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        
        return drawdown.min()
    
    def calculate_classification_metrics(
        self, 
        y_true: pd.Series, 
        y_pred: pd.Series
    ) -> Dict[str, float]:
        """Calculate classification metrics."""
        if len(y_true) == 0 or len(y_pred) == 0:
            return {}
        
        # Convert to binary if needed
        y_true_binary = (y_true > 0).astype(int)
        y_pred_binary = (y_pred > 0.5).astype(int)
        
        return {
            "accuracy": accuracy_score(y_true_binary, y_pred_binary),
            "precision": precision_score(y_true_binary, y_pred_binary, zero_division=0),
            "recall": recall_score(y_true_binary, y_pred_binary, zero_division=0),
            "f1": f1_score(y_true_binary, y_pred_binary, zero_division=0),
        }
    
    def score_model(
        self, 
        y_true: pd.Series, 
        y_pred: pd.Series,
        y_proba: pd.Series = None,
        returns: pd.Series = None,
        equity_curve: pd.Series = None
    ) -> Dict[str, Any]:
        """Calculate comprehensive model score."""
        scores = {}
        
        # Classification metrics
        if len(y_true) > 0 and len(y_pred) > 0:
            scores.update(self.calculate_classification_metrics(y_true, y_pred))
        
        # Risk-adjusted returns
        if returns is not None and len(returns) > 0:
            scores["sharpe_ratio"] = self.calculate_sharpe_ratio(returns)
            scores["sortino_ratio"] = self.calculate_sortino_ratio(returns)
        
        # Drawdown
        if equity_curve is not None and len(equity_curve) > 0:
            scores["max_drawdown"] = self.calculate_max_drawdown(equity_curve)
        
        # Information ratio (if benchmark provided)
        # TODO: Add benchmark comparison
        
        self.logger.info(f"Calculated model scores: {scores}")
        
        return scores
