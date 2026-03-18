"""Signal schema for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Signal:
    """Trading signal data structure."""
    
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: int  # -1 (short), 0 (neutral), 1 (long)
    probability: float  # Probability of prediction
    confidence: float  # Model confidence
    model_name: str  # Source model
    metadata: Optional[Dict] = None
    
    def __post_init__(self):
        # Validate side
        if self.side not in [-1, 0, 1]:
            raise ValueError(f"Invalid side: {self.side}, must be -1, 0, or 1")
        
        # Validate probability
        if not 0 <= self.probability <= 1:
            raise ValueError(f"Invalid probability: {self.probability}, must be in [0, 1]")
        
        # Validate confidence
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Invalid confidence: {self.confidence}, must be in [0, 1]")


class SignalSchema:
    """Schema validation for signals."""
    
    REQUIRED_FIELDS = [
        "timestamp", "symbol", "horizon", "side", 
        "probability", "confidence", "model_name"
    ]
    
    VALID_HORIZONS = [1, 4, 8, 12, 24]
    
    def validate(self, signal: Dict) -> bool:
        """Validate signal dictionary.
        
        Args:
            signal: Signal dictionary
            
        Returns:
            True if valid
        """
        # Check required fields
        for field in self.REQUIRED_FIELDS:
            if field not in signal:
                logger.error("Missing required field", field=field)
                return False
        
        # Validate horizon
        if signal["horizon"] not in self.VALID_HORIZONS:
            logger.error("Invalid horizon", horizon=signal["horizon"])
            return False
        
        # Validate side
        if signal["side"] not in [-1, 0, 1]:
            logger.error("Invalid side", side=signal["side"])
            return False
        
        # Validate probability
        if not 0 <= signal["probability"] <= 1:
            logger.error("Invalid probability", probability=signal["probability"])
            return False
        
        return True
    
    def create_signal(self, data: Dict) -> Optional[Signal]:
        """Create Signal object from dictionary.
        
        Args:
            data: Signal data
            
        Returns:
            Signal object or None if invalid
        """
        if not self.validate(data):
            return None
        
        return Signal(
            timestamp=data["timestamp"],
            symbol=data["symbol"],
            horizon=data["horizon"],
            side=data["side"],
            probability=data["probability"],
            confidence=data["confidence"],
            model_name=data["model_name"],
            metadata=data.get("metadata"),
        )