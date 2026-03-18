"""Consensus gating for BTC Alpha Engine.

Implements consensus-based signal filtering and gating.
"""
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd

from src.common.logging import get_logger
from src.portfolio.signal_schema import Signal, ConsensusSignal
from src.portfolio.ensemble import ModelEnsemble

logger = get_logger(__name__)


class ConsensusGater:
    """Gate signals based on consensus criteria."""
    
    def __init__(self,
                 min_participating_models: int = 2,
                 min_agreement_score: float = 0.6,
                 min_confidence: float = 0.5,
                 ensemble_method: str = "majority_vote"):
        self.min_participating_models = min_participating_models
        self.min_agreement_score = min_agreement_score
        self.min_confidence = min_confidence
        self.ensemble = ModelEnsemble(method=ensemble_method)
        
        self.recent_sharpes: Dict[str, float] = {}
    
    def update_model_weights(self, model_sharpes: Dict[str, float]) -> None:
        """Update model weights based on recent Sharpe ratios.
        
        Args:
            model_sharpes: Dictionary mapping model names to Sharpe ratios
        """
        self.recent_sharpes = model_sharpes
        
        # Convert Sharpe ratios to weights (higher Sharpe = higher weight)
        if model_sharpes:
            min_sharpe = min(model_sharpes.values())
            adjusted_sharpes = {k: v - min_sharpe + 0.1 for k, v in model_sharpes.items()}
            total = sum(adjusted_sharpes.values())
            weights = {k: v / total for k, v in adjusted_sharpes.items()}
            self.ensemble.set_model_weights(weights)
    
    def check_consensus(self, signals: List[Signal]) -> Tuple[bool, Dict[str, Any]]:
        """Check if signals meet consensus criteria.
        
        Args:
            signals: List of signals from different models
            
        Returns:
            Tuple of (passes_consensus, metadata)
        """
        if len(signals) < self.min_participating_models:
            return False, {
                "reason": "insufficient_models",
                "required": self.min_participating_models,
                "actual": len(signals)
            }
        
        # Get consensus
        consensus, confidence, metadata = self.ensemble.combine_signals(signals)
        
        # Check agreement score
        if metadata["agreement_score"] < self.min_agreement_score:
            return False, {
                "reason": "low_agreement",
                "required": self.min_agreement_score,
                "actual": metadata["agreement_score"]
            }
        
        # Check confidence
        if confidence < self.min_confidence:
            return False, {
                "reason": "low_confidence",
                "required": self.min_confidence,
                "actual": confidence
            }
        
        # Check for neutral consensus
        if consensus == 0:
            return False, {
                "reason": "neutral_consensus"
            }
        
        metadata["consensus_side"] = consensus
        metadata["consensus_confidence"] = confidence
        
        return True, metadata
    
    def generate_consensus_signal(self, 
                                   signals: List[Signal],
                                   symbol: str,
                                   timestamp: pd.Timestamp) -> Optional[ConsensusSignal]:
        """Generate consensus signal if criteria are met.
        
        Args:
            signals: List of signals from different models
            symbol: Trading symbol
            timestamp: Signal timestamp
            
        Returns:
            ConsensusSignal if criteria met, None otherwise
        """
        passes, metadata = self.check_consensus(signals)
        
        if not passes:
            logger.debug(f"Consensus failed: {metadata.get('reason')}")
            return None
        
        # Create individual signals dict
        individual_signals = {s.model_name: s for s in signals}
        
        consensus_signal = ConsensusSignal(
            timestamp=timestamp,
            symbol=symbol,
            consensus_side=metadata["consensus_side"],
            consensus_probability=metadata["consensus_confidence"],
            consensus_confidence=metadata["consensus_confidence"],
            participating_models=metadata["participating_models"],
            agreement_score=metadata["agreement_score"],
            individual_signals=individual_signals
        )
        
        logger.info(f"Generated consensus signal: side={consensus_signal.consensus_side}, "
                   f"confidence={consensus_signal.consensus_confidence:.3f}")
        
        return consensus_signal
    
    def filter_by_regime(self, 
                         signal: ConsensusSignal,
                         current_regime: str,
                         allowed_regimes: List[str]) -> bool:
        """Filter signal based on market regime.
        
        Args:
            signal: Consensus signal
            current_regime: Current market regime
            allowed_regimes: List of regimes where trading is allowed
            
        Returns:
            True if signal passes regime filter
        """
        if current_regime not in allowed_regimes:
            logger.debug(f"Signal filtered: regime {current_regime} not in allowed regimes")
            return False
        
        # Additional regime-specific logic
        if current_regime == "trend_up" and signal.consensus_side == -1:
            logger.debug("Short signal filtered in trend_up regime")
            return False
        elif current_regime == "trend_down" and signal.consensus_side == 1:
            logger.debug("Long signal filtered in trend_down regime")
            return False
        
        return True


class MultiHorizonConsensus:
    """Consensus across multiple time horizons."""
    
    def __init__(self, horizons: List[int] = None):
        self.horizons = horizons or [1, 4, 8, 12, 24]
        self.gaters = {h: ConsensusGater() for h in self.horizons}
    
    def generate_multi_horizon_consensus(self,
                                          signals_by_horizon: Dict[int, List[Signal]],
                                          symbol: str,
                                          timestamp: pd.Timestamp) -> Dict[int, Optional[ConsensusSignal]]:
        """Generate consensus signals for each horizon.
        
        Args:
            signals_by_horizon: Dictionary mapping horizons to signal lists
            symbol: Trading symbol
            timestamp: Signal timestamp
            
        Returns:
            Dictionary mapping horizons to consensus signals
        """
        consensus_by_horizon = {}
        
        for horizon in self.horizons:
            signals = signals_by_horizon.get(horizon, [])
            
            if signals:
                consensus = self.gaters[horizon].generate_consensus_signal(
                    signals, symbol, timestamp
                )
                consensus_by_horizon[horizon] = consensus
            else:
                consensus_by_horizon[horizon] = None
        
        return consensus_by_horizon
    
    def align_horizons(self, 
                       consensus_by_horizon: Dict[int, Optional[ConsensusSignal]]) -> Optional[int]:
        """Align signals across horizons to find dominant direction.
        
        Args:
            consensus_by_horizon: Dictionary of consensus signals by horizon
            
        Returns:
            Dominant side (-1, 0, 1) or None if no consensus
        """
        sides = []
        weights = []
        
        for horizon, consensus in consensus_by_horizon.items():
            if consensus is not None:
                sides.append(consensus.consensus_side)
                # Weight by confidence and inverse horizon (shorter = more weight)
                weight = consensus.consensus_confidence / horizon
                weights.append(weight)
        
        if not sides:
            return None
        
        # Weighted vote
        sides = np.array(sides)
        weights = np.array(weights)
        
        long_score = np.sum(weights[sides == 1])
        short_score = np.sum(weights[sides == -1])
        
        if long_score > short_score * 1.5:
            return 1
        elif short_score > long_score * 1.5:
            return -1
        else:
            return 0