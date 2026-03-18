#!/usr/bin/env python3
"""Scoring and evaluation metrics for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score
)

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
    """Calculate Sharpe ratio."""
    if len(returns) == 0:
        return 0.0
    
    excess_returns = returns - risk_free_rate
    
    if np.std(excess_returns) == 0:
        return 0.0
    
    sharpe = np.mean(excess_returns) / np.std(excess_returns)
    
    # Annualize (assuming hourly returns)
    sharpe_annualized = sharpe * np.sqrt(365 * 24)
    
    return sharpe_annualized


def calculate_sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
    """Calculate Sortino ratio (downside deviation only)."""
    if len(returns) == 0:
        return 0.0
    
    excess_returns = returns - risk_free_rate
    downside_returns = excess_returns[excess_returns < 0]
    
    if len(downside_returns) == 0 or np.std(downside_returns) == 0:
        return 0.0
    
    sortino = np.mean(excess_returns) / np.std(downside_returns)
    
    # Annualize
    sortino_annualized = sortino * np.sqrt(365 * 24)
    
    return sortino_annualized


def calculate_max_drawdown(equity_curve: np.ndarray) -> float:
    """Calculate maximum drawdown."""
    if len(equity_curve) == 0:
        return 0.0
    
    # Calculate running maximum
    running_max = np.maximum.accumulate(equity_curve)
    
    # Calculate drawdown
    drawdown = (equity_curve - running_max) / running_max
    
    # Return maximum drawdown (negative value)
    return np.min(drawdown)


def calculate_calmar_ratio(returns: np.ndarray, equity_curve: np.ndarray) -> float:
    """Calculate Calmar ratio (return / max drawdown)."""
    if len(returns) == 0 or len(equity_curve) == 0:
        return 0.0
    
    max_dd = calculate_max_drawdown(equity_curve)
    
    if max_dd == 0:
        return 0.0
    
    total_return = equity_curve[-1] / equity_curve[0] - 1
    
    return total_return / abs(max_dd)


def calculate_win_rate(returns: np.ndarray) -> float:
    """Calculate win rate (percentage of positive returns)."""
    if len(returns) == 0:
        return 0.0
    
    return np.sum(returns > 0) / len(returns)


def calculate_profit_factor(returns: np.ndarray) -> float:
    """Calculate profit factor (gross profit / gross loss)."""
    if len(returns) == 0:
        return 0.0
    
    gross_profit = np.sum(returns[returns > 0])
    gross_loss = abs(np.sum(returns[returns < 0]))
    
    if gross_loss == 0:
        return float('inf') if gross_profit > 0 else 0.0
    
    return gross_profit / gross_loss


def calculate_classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Calculate classification metrics."""
    metrics = {}
    
    # Accuracy
    metrics['accuracy'] = accuracy_score(y_true, y_pred)
    
    # Precision, recall, F1 (macro average)
    try:
        metrics['precision'] = precision_score(y_true, y_pred, average='macro', zero_division=0)
        metrics['recall'] = recall_score(y_true, y_pred, average='macro', zero_division=0)
        metrics['f1'] = f1_score(y_true, y_pred, average='macro', zero_division=0)
    except Exception as e:
        logger.warning(f"Could not calculate precision/recall/f1: {e}")
        metrics['precision'] = 0.0
        metrics['recall'] = 0.0
        metrics['f1'] = 0.0
    
    return metrics


def calculate_directional_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calculate directional accuracy (for regression tasks)."""
    if len(y_true) == 0 or len(y_pred) == 0:
        return 0.0
    
    # Calculate direction of actual and predicted
    true_direction = np.sign(y_true)
    pred_direction = np.sign(y_pred)
    
    # Calculate accuracy
    correct = np.sum(true_direction == pred_direction)
    
    return correct / len(y_true)


def calculate_all_metrics(y_true: np.ndarray, y_pred: np.ndarray, 
                         returns: Optional[np.ndarray] = None,
                         equity_curve: Optional[np.ndarray] = None) -> Dict[str, float]:
    """Calculate all metrics."""
    metrics = {}
    
    # Classification metrics
    metrics.update(calculate_classification_metrics(y_true, y_pred))
    
    # Directional accuracy
    metrics['directional_accuracy'] = calculate_directional_accuracy(y_true, y_pred)
    
    # Financial metrics (if returns provided)
    if returns is not None:
        metrics['sharpe_ratio'] = calculate_sharpe_ratio(returns)
        metrics['sortino_ratio'] = calculate_sortino_ratio(returns)
        metrics['win_rate'] = calculate_win_rate(returns)
        metrics['profit_factor'] = calculate_profit_factor(returns)
    
    # Drawdown metrics (if equity curve provided)
    if equity_curve is not None:
        metrics['max_drawdown'] = calculate_max_drawdown(equity_curve)
        
        if returns is not None:
            metrics['calmar_ratio'] = calculate_calmar_ratio(returns, equity_curve)
    
    return metrics


def print_metrics_report(metrics: Dict[str, float]) -> None:
    """Print formatted metrics report."""
    print("\n" + "="*50)
    print("METRICS REPORT")
    print("="*50)
    
    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key:30s}: {value:10.4f}")
        else:
            print(f"{key:30s}: {value}")
    
    print("="*50)


if __name__ == "__main__":
    # Test metrics
    y_true = np.array([1, -1, 0, 1, -1, 1, 0, -1, 1, 1])
    y_pred = np.array([1, -1, 0, 1, 1, 1, 0, -1, -1, 1])
    returns = np.array([0.01, -0.005, 0, 0.02, -0.01, 0.015, 0, -0.008, 0.012, 0.018])
    equity = np.cumprod(1 + returns)
    
    metrics = calculate_all_metrics(y_true, y_pred, returns, equity)
    print_metrics_report(metrics)
