#!/usr/bin/env python3
"""Ensemble methods for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime

from src.common.log_config import get_logger
from src.portfolio.signal_schema import Signal, SignalSide, ConsensusSignal

logger = get_logger(__name__)


def weighted_average_ensemble(signals: List[Signal], 
                               weights: Optional[np.ndarray] = None) -> ConsensusSignal:
    """Combine signals using weighted average."""
    if not signals:
        raise ValueError("No signals provided for ensemble")
    
    # Default equal weights
    if weights is None:
        weights = np.ones(len(signals)) / len(signals)
    else:
        weights = weights / np.sum(weights)  # Normalize
    
    # Calculate weighted side
    weighted_side = sum(s.side.value * w for s, w in zip(signals, weights))
    
    # Determine consensus side
    if weighted_side > 0.2:
        consensus_side = SignalSide.LONG
    elif weighted_side < -0.2:
        consensus_side = SignalSide.SHORT
    else:
        consensus_side = SignalSide.NEUTRAL
    
    # Calculate weighted confidence
    weighted_confidence = sum(s.confidence * w for s, w in zip(signals, weights))
    
    # Calculate agreement score
    sides = [s.side for s in signals]
    majority_side = max(set(sides), key=sides.count)
    agreement_score = sides.count(majority_side) / len(sides)
    
    return ConsensusSignal(
        timestamp=signals[0].timestamp,
        symbol=signals[0].symbol,
        side=consensus_side,
        confidence=weighted_confidence,
        contributing_signals=signals,
        agreement_score=agreement_score
    )


def majority_vote_ensemble(signals: List[Signal], 
                            min_agreement: float = 0.6) -> ConsensusSignal:
    """Combine signals using majority vote."""
    if not signals:
        raise ValueError("No signals provided for ensemble")
    
    # Count votes
    sides = [s.side for s in signals]
    long_votes = sides.count(SignalSide.LONG)
    short_votes = sides.count(SignalSide.SHORT)
    neutral_votes = sides.count(SignalSide.NEUTRAL)
    
    total_votes = len(signals)
    
    # Determine consensus
    if long_votes / total_votes >= min_agreement:
        consensus_side = SignalSide.LONG
        agreement_score = long_votes / total_votes
    elif short_votes / total_votes >= min_agreement:
        consensus_side = SignalSide.SHORT
        agreement_score = short_votes / total_votes
    elif neutral_votes / total_votes >= min_agreement:
        consensus_side = SignalSide.NEUTRAL
        agreement_score = neutral_votes / total_votes
    else:
        consensus_side = SignalSide.NEUTRAL
        agreement_score = max(long_votes, short_votes, neutral_votes) / total_votes
    
    # Average confidence
    avg_confidence = np.mean([s.confidence for s in signals])
    
    return ConsensusSignal(
        timestamp=signals[0].timestamp,
        symbol=signals[0].symbol,
        side=consensus_side,
        confidence=avg_confidence,
        contributing_signals=signals,
        agreement_score=agreement_score
    )


def bayesian_ensemble(signals: List[Signal], 
                       prior: Optional[Dict[SignalSide, float]] = None) -> ConsensusSignal:
    """Combine signals using Bayesian updating."""
    if not signals:
        raise ValueError("No signals provided for ensemble")
    
    # Default uniform prior
    if prior is None:
        prior = {SignalSide.LONG: 1/3, SignalSide.SHORT: 1/3, SignalSide.NEUTRAL: 1/3}
    
    # Update beliefs based on signals
    posterior = prior.copy()
    
    for signal in signals:
        # Likelihood based on signal confidence
        likelihood = signal.confidence if signal.side != SignalSide.NEUTRAL else 0.5
        
        # Update posterior
        posterior[signal.side] *= likelihood
    
    # Normalize
    total = sum(posterior.values())
    posterior = {k: v / total for k, v in posterior.items()}
    
    # Select side with highest posterior
    consensus_side = max(posterior, key=posterior.get)
    confidence = posterior[consensus_side]
    
    # Calculate agreement
    sides = [s.side for s in signals]
    agreement_score = sides.count(consensus_side) / len(sides)
    
    return ConsensusSignal(
        timestamp=signals[0].timestamp,
        symbol=signals[0].symbol,
        side=consensus_side,
        confidence=confidence,
        contributing_signals=signals,
        agreement_score=agreement_score
    )


def create_ensemble(signals: List[Signal], 
                    method: str = "weighted_average",
                    **kwargs) -> ConsensusSignal:
    """Factory function to create ensemble."""
    if method == "weighted_average":
        return weighted_average_ensemble(signals, kwargs.get('weights'))
    elif method == "majority_vote":
        return majority_vote_ensemble(signals, kwargs.get('min_agreement', 0.6))
    elif method == "bayesian":
        return bayesian_ensemble(signals, kwargs.get('prior'))
    else:
        raise ValueError(f"Unknown ensemble method: {method}")
