"""Scoring module for BTC Alpha Engine."""
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    log_loss,
    precision_recall_fscore_support,
    roc_auc_score,
)

from src.common.logging import get_logger

logger = get_logger(__name__)


class Scorer:
    """Calculate performance metrics for models."""
    
    def __init__(self):
        pass
    
    def calculate_returns(
        self,
        predictions: np.ndarray,
        actual_returns: np.ndarray,
    ) -> Dict[str, float]:
        """Calculate strategy returns.
        
        Args:
            predictions: Model predictions (-1, 0, 1)
            actual_returns: Actual forward returns
            
        Returns:
            Dictionary of return metrics
        """
        # Strategy returns (only trade when prediction != 0)
        mask = predictions != 0
        if mask.sum() == 0:
            return {
                "total_return": 0.0,
                "avg_return": 0.0,
                "hit_rate": 0.0,
                "trades": 0,
            }
        
        strategy_returns = predictions[mask] * actual_returns[mask]
        
        return {
            "total_return": float(strategy_returns.sum()),
            "avg_return": float(strategy_returns.mean()),
            "hit_rate": float((strategy_returns > 0).mean()),
            "trades": int(mask.sum()),
        }
    
    def calculate_sharpe(
        self,
        returns: np.ndarray,
        risk_free_rate: float = 0.0,
        periods_per_year: int = 365 * 24,  # Hourly data
    ) -> float:
        """Calculate annualized Sharpe ratio.
        
        Args:
            returns: Array of returns
            risk_free_rate: Risk-free rate
            periods_per_year: Number of periods per year
            
        Returns:
            Annualized Sharpe ratio
        """
        if len(returns) < 2 or returns.std() == 0:
            return 0.0
        
        excess_returns = returns - risk_free_rate / periods_per_year
        sharpe = excess_returns.mean() / excess_returns.std()
        
        # Annualize
        return sharpe * np.sqrt(periods_per_year)
    
    def calculate_sortino(
        self,
        returns: np.ndarray,
        risk_free_rate: float = 0.0,
        periods_per_year: int = 365 * 24,
    ) -> float:
        """Calculate annualized Sortino ratio.
        
        Args:
            returns: Array of returns
            risk_free_rate: Risk-free rate
            periods_per_year: Number of periods per year
            
        Returns:
            Annualized Sortino ratio
        """
        if len(returns) < 2:
            return 0.0
        
        excess_returns = returns - risk_free_rate / periods_per_year
        downside_returns = excess_returns[excess_returns < 0]
        
        if len(downside_returns) == 0 or downside_returns.std() == 0:
            return np.inf if excess_returns.mean() > 0 else 0.0
        
        sortino = excess_returns.mean() / downside_returns.std()
        
        return sortino * np.sqrt(periods_per_year)
    
    def calculate_max_drawdown(
        self,
        returns: np.ndarray,
    ) -> float:
        """Calculate maximum drawdown.
        
        Args:
            returns: Array of returns
            
        Returns:
            Maximum drawdown (negative number)
        """
        cumulative = (1 + returns).cumprod()
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        
        return float(drawdown.min())
    
    def calculate_calmar(
        self,
        returns: np.ndarray,
        periods_per_year: int = 365 * 24,
    ) -> float:
        """Calculate Calmar ratio.
        
        Args:
            returns: Array of returns
            periods_per_year: Number of periods per year
            
        Returns:
            Calmar ratio
        """
        if len(returns) < 2:
            return 0.0
        
        annual_return = returns.mean() * periods_per_year
        max_dd = abs(self.calculate_max_drawdown(returns))
        
        if max_dd == 0:
            return np.inf if annual_return > 0 else 0.0
        
        return annual_return / max_dd
    
    def score_classification(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: Optional[np.ndarray] = None,
    ) -> Dict[str, float]:
        """Calculate classification metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities
            
        Returns:
            Dictionary of metrics
        """
        metrics = {
            "accuracy": float(accuracy_score(y_true, y_pred)),
        }
        
        # Precision, recall, F1 for each class
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, average=None, zero_division=0
        )
        
        for i, label in enumerate([-1, 0, 1]):
            if i < len(precision):
                metrics[f"precision_{label}"] = float(precision[i])
                metrics[f"recall_{label}"] = float(recall[i])
                metrics[f"f1_{label}"] = float(f1[i])
        
        # Macro averages
        metrics["precision_macro"] = float(precision.mean())
        metrics["recall_macro"] = float(recall.mean())
        metrics["f1_macro"] = float(f1.mean())
        
        # Log loss if probabilities provided
        if y_proba is not None:
            try:
                metrics["log_loss"] = float(log_loss(y_true, y_proba))
            except Exception:
                pass
        
        return metrics
    
    def score_strategy(
        self,
        predictions: np.ndarray,
        actual_returns: np.ndarray,
    ) -> Dict[str, float]:
        """Calculate strategy performance metrics.
        
        Args:
            predictions: Model predictions
            actual_returns: Actual forward returns
            
        Returns:
            Dictionary of strategy metrics
        """
        # Filter to non-zero predictions
        mask = predictions != 0
        if mask.sum() == 0:
            return {
                "sharpe": 0.0,
                "sortino": 0.0,
                "max_drawdown": 0.0,
                "calmar": 0.0,
                "total_return": 0.0,
                "hit_rate": 0.0,
                "trades": 0,
            }
        
        strategy_returns = predictions[mask] * actual_returns[mask]
        
        metrics = {
            "sharpe": self.calculate_sharpe(strategy_returns),
            "sortino": self.calculate_sortino(strategy_returns),
            "max_drawdown": self.calculate_max_drawdown(strategy_returns),
            "calmar": self.calculate_calmar(strategy_returns),
        }
        
        # Add return metrics
        metrics.update(self.calculate_returns(predictions, actual_returns))
        
        return metrics
    
    def generate_report(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        actual_returns: np.ndarray,
        y_proba: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Generate comprehensive performance report.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            actual_returns: Actual forward returns
            y_proba: Predicted probabilities
            
        Returns:
            Dictionary with all metrics
        """
        report = {
            "classification": self.score_classification(y_true, y_pred, y_proba),
            "strategy": self.score_strategy(y_pred, actual_returns),
        }
        
        # Confusion matrix
        report["confusion_matrix"] = confusion_matrix(
            y_true, y_pred, labels=[-1, 0, 1]
        ).tolist()
        
        return report