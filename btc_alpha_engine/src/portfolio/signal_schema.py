#!/usr/bin/env python3
"""Signal schema for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class SignalSide(Enum):
    """Signal side enumeration."""
    SHORT = -1
    NEUTRAL = 0
    LONG = 1


class SignalConfidence(Enum):
    """Signal confidence levels."""
    LOW = 0.3
    MEDIUM = 0.5
    HIGH = 0.7
    VERY_HIGH = 0.9


@dataclass
class Signal:
    """Trading signal data class."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: SignalSide
    probability: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    model_name: str
    model_version: str
    features: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Validate signal values."""
        if not 0 <= self.probability <= 1:
            raise ValueError(f"Probability must be between 0 and 1, got {self.probability}")
        
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Confidence must be between 0 and 1, got {self.confidence}")
        
        if self.horizon not in [1, 4, 8, 12, 24]:
            raise ValueError(f"Invalid horizon: {self.horizon}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert signal to dictionary."""
        return {
            'timestamp': self.timestamp.isoformat(),
            'symbol': self.symbol,
            'horizon': self.horizon,
            'side': self.side.value,
            'probability': self.probability,
            'confidence': self.confidence,
            'model_name': self.model_name,
            'model_version': self.model_version,
            'features': self.features,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Signal":
        """Create signal from dictionary."""
        return cls(
            timestamp=datetime.fromisoformat(data['timestamp']),
            symbol=data['symbol'],
            horizon=data['horizon'],
            side=SignalSide(data['side']),
            probability=data['probability'],
            confidence=data['confidence'],
            model_name=data['model_name'],
            model_version=data['model_version'],
            features=data.get('features'),
            metadata=data.get('metadata')
        )


@dataclass
class ConsensusSignal:
    """Consensus signal from multiple models."""
    timestamp: datetime
    symbol: str
    side: SignalSide
    confidence: float
    contributing_signals: List[Signal]
    agreement_score: float  # 0.0 to 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert consensus signal to dictionary."""
        return {
            'timestamp': self.timestamp.isoformat(),
            'symbol': self.symbol,
            'side': self.side.value,
            'confidence': self.confidence,
            'contributing_signals': [s.to_dict() for s in self.contributing_signals],
            'agreement_score': self.agreement_score
        }


def validate_signal(signal: Signal) -> bool:
    """Validate a trading signal."""
    try:
        # Re-validate through post_init
        Signal(
            timestamp=signal.timestamp,
            symbol=signal.symbol,
            horizon=signal.horizon,
            side=signal.side,
            probability=signal.probability,
            confidence=signal.confidence,
            model_name=signal.model_name,
            model_version=signal.model_version
        )
        return True
    except ValueError as e:
        return False


def filter_signals_by_confidence(signals: List[Signal], 
                                  min_confidence: float = 0.5) -> List[Signal]:
    """Filter signals by minimum confidence."""
    return [s for s in signals if s.confidence >= min_confidence]


def filter_signals_by_horizon(signals: List[Signal], 
                               horizons: List[int]) -> List[Signal]:
    """Filter signals by horizon."""
    return [s for s in signals if s.horizon in horizons]
