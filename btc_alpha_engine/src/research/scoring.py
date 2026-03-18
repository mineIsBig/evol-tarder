"""Scoring and metrics for BTC Alpha Engine.

Implements various performance metrics for model evaluation.
"""
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score,
    log_loss
)

from src.common.logging import get_logger

logger = get_logger(__name__)


class ModelScorer:
    """Calculate various performance metrics for models."""
    
    def __init__(self):
        self.metrics = {}
    
    def calculate_classification_metrics(self, 
                                          y_true: np.ndarray,
                                          y_pred: np.ndarray,
                                          y_proba: Optional[np.ndarray] = None) -> Dict[str, float]:
        """Calculate classification metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities (optional)
            
        Returns:
            Dictionary of metrics
        """
        metrics = {}
        
        # Basic classification metrics
        metrics["accuracy"] = accuracy_score(y_true, y_pred)
        
        # Handle multiclass
        try:
            metrics["precision_macro"] = precision_score(y_true, y_pred, average="macro", zero_division=0)
            metrics["recall_macro"] = recall_score(y_true, y_pred, average="macro", zero_division=0)
            metrics["f1_macro"] = f1_score(y_true, y_pred, average="macro", zero_division=0)
            
            metrics["precision_weighted"] = precision_score(y_true, y_pred, average="weighted", zero_division=0)
            metrics["recall_weighted"] = recall_score(y_true, y_pred, average="weighted", zero_division=0)
            metrics["f1_weighted"] = f1_score(y_true, y_pred, average="weighted", zero_division=0)
        except Exception as e:
            logger.warning(f"Error calculating classification metrics: {e}")
        
        # Per-class metrics
        try:
            precision_per_class = precision_score(y_true, y_pred, average=None, zero_division=0)
            recall_per_class = recall_score(y_true, y_pred, average=None, zero_division=0)
            
            for i, (p, r) in enumerate(zip(precision_per_class, recall_per_class)):
                metrics[f"precision_class_{i}"] = p
                metrics[f"recall_class_{i}"] = r
        except Exception as e:
            logger.warning(f"Error calculating per-class metrics: {e}")
        
        # Log loss (if probabilities provided)
        if y_proba is not None:
            try:
                metrics["log_loss"] = log_loss(y_true, y_proba)
            except Exception as e:
                logger.warning(f"Error calculating log loss: {e}")
        
        return metrics
    
    def calculate_financial_metrics(self,
                                   returns: pd.Series,
                                   predictions: np.ndarray,
                                   labels: np.ndarray) -> Dict[str, float]:
        """Calculate financial performance metrics.
        
        Args:
            returns: Series of returns
            predictions: Model predictions
            labels: True labels
            
        Returns:
            Dictionary of financial metrics
        """
        metrics = {}
        
        # Strategy returns (only when we have a position)
        strategy_returns = returns * predictions
        
        # Total return
        metrics["total_return"] = strategy_returns.sum()
        
        # Annualized return
        n_periods = len(strategy_returns)
        if n_periods > 0:
            metrics["annualized_return"] = strategy_returns.mean() * 365 * 24
        
        # Volatility (annualized)
        metrics["volatility"] = strategy_returns.std() * np.sqrt(365 * 24)
        
        # Sharpe ratio
        if metrics["volatility"] > 0:
            metrics["sharpe_ratio"] = metrics["annualized_return"] / metrics["volatility"]
        else:
            metrics["sharpe_ratio"] = 0
        
        # Sortino ratio (downside deviation)
        downside_returns = strategy_returns[strategy_returns < 0]
        downside_std = downside_returns.std() * np.sqrt(365 * 24) if len(downside_returns) > 0 else 0
        if downside_std > 0:
            metrics["sortino_ratio"] = metrics["annualized_return"] / downside_std
        else:
            metrics["sortino_ratio"] = 0
        
        # Maximum drawdown
        cumulative = (1 + strategy_returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        metrics["max_drawdown"] = drawdown.min()
        
        # Calmar ratio
        if abs(metrics["max_drawdown"]) > 0:
            metrics["calmar_ratio"] = metrics["annualized_return"] / abs(metrics["max_drawdown"])
        else:
            metrics["calmar_ratio"] = 0
        
        # Win rate
        winning_trades = strategy_returns > 0
        if len(strategy_returns) > 0:
            metrics["win_rate"] = winning_trades.sum() / len(strategy_returns)
        else:
            metrics["win_rate"] = 0
        
        # Profit factor
        gross_profit = strategy_returns[strategy_returns > 0].sum()
        gross_loss = abs(strategy_returns[strategy_returns < 0].sum())
        if gross_loss > 0:
            metrics["profit_factor"] = gross_profit / gross_loss
        else:
            metrics["profit_factor"] = np.inf if gross_profit > 0 else 0
        
        # Information ratio (vs buy and hold)
        benchmark_returns = returns
        active_returns = strategy_returns - benchmark_returns
        if active_returns.std() > 0:
            metrics["information_ratio"] = active_returns.mean() / active_returns.std() * np.sqrt(365 * 24)
        else:
            metrics["information_ratio"] = 0
        
        return metrics
    
    def calculate_risk_metrics(self, returns: pd.Series) -> Dict[str, float]:
        """Calculate risk metrics.
        
        Args:
            returns: Series of returns
            
        Returns:
            Dictionary of risk metrics
        """
        metrics = {}
        
        # Value at Risk (VaR)
        metrics["var_95"] = np.percentile(returns, 5)
        metrics["var_99"] = np.percentile(returns, 1)
        
        # Conditional VaR (CVaR)
        metrics["cvar_95"] = returns[returns <= metrics["var_95"]].mean()
        metrics["cvar_99"] = returns[returns <= metrics["var_99"]].mean()
        
        # Skewness and kurtosis
        metrics["skewness"] = returns.skew()
        metrics["kurtosis"] = returns.kurtosis()
        
        # Tail ratio
        metrics["tail_ratio"] = abs(np.percentile(returns, 95) / np.percentile(returns, 5))
        
        return metrics
    
    def calculate_all_metrics(self,
                             y_true: np.ndarray,
                             y_pred: np.ndarray,
                             returns: pd.Series,
                             y_proba: Optional[np.ndarray] = None) -> Dict[str, float]:
        """Calculate all metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            returns: Series of returns
            y_proba: Predicted probabilities (optional)
            
        Returns:
            Dictionary of all metrics
        """
        metrics = {}
        
        # Classification metrics
        metrics.update(self.calculate_classification_metrics(y_true, y_pred, y_proba))
        
        # Financial metrics
        metrics.update(self.calculate_financial_metrics(returns, y_pred, y_true))
        
        # Risk metrics
        metrics.update(self.calculate_risk_metrics(returns))
        
        return metrics


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0) -> float:
    """Calculate Sharpe ratio.
    
    Args:
        returns: Series of returns
        risk_free_rate: Risk-free rate (annualized)
        
    Returns:
        Sharpe ratio
    """
    excess_returns = returns - risk_free_rate / (365 * 24)
    if excess_returns.std() == 0:
        return 0
    return excess_returns.mean() / excess_returns.std() * np.sqrt(365 * 24)


def calculate_max_drawdown(equity_curve: pd.Series) -> Tuple[float, int, int]:
    """Calculate maximum drawdown.
    
    Args:
        equity_curve: Series of equity values
        
    Returns:
        Tuple of (max_drawdown, peak_idx, trough_idx)
    """
    rolling_max = equity_curve.expanding().max()
    drawdown = (equity_curve - rolling_max) / rolling_max
    
    max_dd = drawdown.min()
    trough_idx = drawdown.idxmin()
    peak_idx = equity_curve.loc[:trough_idx].idxmax()
    
    return max_dd, peak_idx, trough_idx


def calculate_calmar_ratio(returns: pd.Series, max_dd: Optional[float] = None) -> float:
    """Calculate Calmar ratio.
    
    Args:
        returns: Series of returns
        max_dd: Maximum drawdown (optional, will calculate if not provided)
        
    Returns:
        Calmar ratio
    """
    annualized_return = returns.mean() * 365 * 24
    
    if max_dd is None:
        equity_curve = (1 + returns).cumprod()
        max_dd, _, _ = calculate_max_drawdown(equity_curve)
    
    if abs(max_dd) == 0:
        return 0
    
    return annualized_return / abs(max_dd)