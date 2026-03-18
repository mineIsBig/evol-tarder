"""Signal schema for BTC Alpha Engine.

Defines the structure of trading signals.
"""
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class Signal(BaseModel):
    """Trading signal from a model."""
    
    timestamp: datetime = Field(..., description="Signal timestamp")
    symbol: str = Field(..., description="Trading symbol")
    horizon: int = Field(..., description="Prediction horizon in hours")
    side: int = Field(..., description="Signal side: -1 (short), 0 (neutral), 1 (long)")
    probability: float = Field(..., description="Predicted probability", ge=0, le=1)
    confidence: float = Field(..., description="Signal confidence", ge=0, le=1)
    model_name: str = Field(..., description="Name of the model generating the signal")
    expected_return: Optional[float] = Field(None, description="Expected return")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    class Config:
        frozen = True


class ConsensusSignal(BaseModel):
    """Consensus signal from multiple models."""
    
    timestamp: datetime = Field(..., description="Signal timestamp")
    symbol: str = Field(..., description="Trading symbol")
    consensus_side: int = Field(..., description="Consensus side: -1, 0, 1")
    consensus_probability: float = Field(..., description="Consensus probability")
    consensus_confidence: float = Field(..., description="Consensus confidence")
    participating_models: int = Field(..., description="Number of models in consensus")
    agreement_score: float = Field(..., description="Agreement score between models")
    individual_signals: Dict[str, Signal] = Field(..., description="Individual model signals")
    
    class Config:
        frozen = True


class SizedSignal(BaseModel):
    """Signal with position sizing applied."""
    
    timestamp: datetime = Field(..., description="Signal timestamp")
    symbol: str = Field(..., description="Trading symbol")
    side: int = Field(..., description="Signal side: -1, 0, 1")
    target_position: float = Field(..., description="Target position size in base currency")
    target_notional: float = Field(..., description="Target notional value")
    confidence: float = Field(..., description="Signal confidence")
    sizing_method: str = Field(..., description="Method used for sizing")
    risk_fraction: float = Field(..., description="Fraction of risk budget used")
    
    class Config:
        frozen = True


class SignalBatch(BaseModel):
    """Batch of signals for processing."""
    
    timestamp: datetime = Field(..., description="Batch timestamp")
    signals: list = Field(..., description="List of signals")
    
    class Config:
        frozen = True