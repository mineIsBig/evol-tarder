#!/usr/bin/env python3
"""Consensus gating for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime

from src.common.log_config import get_logger
from src.portfolio.signal_schema import Signal, SignalSide, ConsensusSignal
from src.portfolio.ensemble import create_ensemble

logger = get_logger(__name__)


class ConsensusGating:
    """Consensus gating across multiple horizons and models."""
    
    def __init__(self, 
                 min_agreement: float = 0.6,
                 min_confidence: float = 0.5,
                 ensemble_method: str = "weighted_average"):
        self.min_agreement = min_agreement
        self.min_confidence = min_confidence
        self.ensemble_method = ensemble_method
    
    def gate_signals(self, signals: List[Signal]) -> Optional[ConsensusSignal]:
        """Apply consensus gating to signals.
        
        Returns None if consensus criteria are not met.
        """
        if not signals:
            return None
        
        # Create ensemble
        consensus = create_ensemble(signals, method=self.ensemble_method)
        
        # Check if consensus meets criteria
        if consensus.agreement_score < self.min_agreement:
            logger.info(f"Consensus agreement {consensus.agreement_score:.2f} below threshold {self.min_agreement}")
            return None
        
        if consensus.confidence < self.min_confidence:
            logger.info(f"Consensus confidence {consensus.confidence:.2f} below threshold {self.min_confidence}")
            return None
        
        logger.info(f"Consensus passed: side={consensus.side.name}, "
                   f"confidence={consensus.confidence:.2f}, agreement={consensus.agreement_score:.2f}")
        
        return consensus
    
    def gate_multi_horizon(self, 
                           horizon_signals: Dict[int, List[Signal]]) -> Optional[ConsensusSignal]:
        """Apply consensus gating across multiple horizons.
        
        Returns consensus only if multiple horizons agree.
        """
        # Get consensus for each horizon
        horizon_consensus = {}
        
        for horizon, signals in horizon_signals.items():
            consensus = self.gate_signals(signals)
            if consensus:
                horizon_consensus[horizon] = consensus
        
        if len(horizon_consensus) < 2:
            logger.info("Insufficient horizon consensus")
            return None
        
        # Check if horizons agree
        sides = [c.side for c in horizon_consensus.values()]
        
        if len(set(sides)) > 1:
            logger.info("Horizons disagree on direction")
            return None
        
        # Create multi-horizon consensus
        all_signals = []
        for signals in horizon_signals.values():
            all_signals.extend(signals)
        
        return create_ensemble(all_signals, method=self.ensemble_method)


def calculate_sharpe_weighted_consensus(signals: List[Signal],
                                        model_sharpes: Dict[str, float]) -> ConsensusSignal:
    """Create consensus weighted by model Sharpe ratios."""
    # Get weights from Sharpe ratios
    weights = []
    for signal in signals:
        sharpe = model_sharpes.get(signal.model_name, 0)
        # Convert Sharpe to weight (higher Sharpe = higher weight)
        weight = max(0, sharpe)  # Only positive Sharpe
        weights.append(weight)
    
    weights = np.array(weights)
    
    # If all weights are zero, use equal weights
    if np.sum(weights) == 0:
        weights = np.ones(len(signals)) / len(signals)
    else:
        weights = weights / np.sum(weights)
    
    return create_ensemble(signals, method="weighted_average", weights=weights)


def calculate_calibration_weighted_consensus(signals: List[Signal],
                                              model_calibration: Dict[str, float]) -> ConsensusSignal:
    """Create consensus weighted by model calibration quality."""
    # Get weights from calibration (lower calibration error = higher weight)
    weights = []
    for signal in signals:
        cal_error = model_calibration.get(signal.model_name, 1.0)
        weight = 1.0 / (cal_error + 0.01)  # Inverse of calibration error
        weights.append(weight)
    
    weights = np.array(weights)
    weights = weights / np.sum(weights)
    
    return create_ensemble(signals, method="weighted_average", weights=weights)
