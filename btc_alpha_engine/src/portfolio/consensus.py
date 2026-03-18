"""Consensus gating for BTC Alpha Engine."""
from typing import Dict, List, Optional

from src.common.logging import get_logger
from src.portfolio.signal_schema import Signal

logger = get_logger(__name__)


class ConsensusGating:
    """Gate trading signals based on consensus across horizons."""
    
    def __init__(
        self,
        min_consensus: float = 0.6,
        min_models: int = 2,
    ):
        self.min_consensus = min_consensus
        self.min_models = min_models
    
    def check_consensus(
        self,
        signals: List[Signal],
    ) -> Dict:
        """Check consensus across multiple signals.
        
        Args:
            signals: List of signals from different models/horizons
            
        Returns:
            Dictionary with consensus analysis
        """
        if len(signals) < self.min_models:
            return {
                "has_consensus": False,
                "reason": "insufficient_signals",
                "consensus_score": 0.0,
            }
        
        # Count signals by side
        long_count = sum(1 for s in signals if s.side == 1)
        short_count = sum(1 for s in signals if s.side == -1)
        neutral_count = sum(1 for s in signals if s.side == 0)
        
        total = len(signals)
        
        # Calculate consensus scores
        long_consensus = long_count / total
        short_consensus = short_count / total
        neutral_consensus = neutral_count / total
        
        # Determine dominant signal
        max_consensus = max(long_consensus, short_consensus, neutral_consensus)
        
        if max_consensus >= self.min_consensus:
            if long_consensus == max_consensus:
                consensus_side = 1
            elif short_consensus == max_consensus:
                consensus_side = -1
            else:
                consensus_side = 0
            
            return {
                "has_consensus": True,
                "consensus_side": consensus_side,
                "consensus_score": max_consensus,
                "long_pct": long_consensus,
                "short_pct": short_consensus,
                "neutral_pct": neutral_consensus,
                "n_signals": total,
            }
        
        return {
            "has_consensus": False,
            "reason": "low_consensus",
            "consensus_score": max_consensus,
            "long_pct": long_consensus,
            "short_pct": short_consensus,
            "neutral_pct": neutral_consensus,
            "n_signals": total,
        }
    
    def gate_signal(
        self,
        signal: Signal,
        supporting_signals: List[Signal],
    ) -> Optional[Signal]:
        """Gate a signal based on consensus.
        
        Args:
            signal: Primary signal
            supporting_signals: Supporting signals from other models
            
        Returns:
            Gated signal or None if consensus not met
        """
        all_signals = [signal] + supporting_signals
        
        consensus = self.check_consensus(all_signals)
        
        if not consensus["has_consensus"]:
            logger.info(
                "Signal blocked by consensus gate",
                reason=consensus["reason"],
                score=consensus["consensus_score"],
            )
            return None
        
        # Check if consensus aligns with primary signal
        if consensus["consensus_side"] != signal.side:
            logger.info(
                "Signal blocked: consensus mismatch",
                signal_side=signal.side,
                consensus_side=consensus["consensus_side"],
            )
            return None
        
        # Enhance signal with consensus info
        gated_signal = Signal(
            timestamp=signal.timestamp,
            symbol=signal.symbol,
            horizon=signal.horizon,
            side=signal.side,
            probability=signal.probability * consensus["consensus_score"],
            confidence=signal.confidence * consensus["consensus_score"],
            model_name=signal.model_name,
            metadata={
                **(signal.metadata or {}),
                "consensus": consensus,
            },
        )
        
        logger.info(
            "Signal passed consensus gate",
            side=gated_signal.side,
            consensus_score=consensus["consensus_score"],
        )
        
        return gated_signal