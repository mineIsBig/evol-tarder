"""Position synchronization for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class PositionSync:
    """Synchronize positions between internal state and exchange."""
    
    def __init__(self):
        self.last_sync_time: Optional[datetime] = None
        self.sync_interval_seconds = 60  # Sync every minute
    
    def should_sync(self) -> bool:
        """Check if sync is due.
        
        Returns:
            True if sync is due
        """
        if self.last_sync_time is None:
            return True
        
        elapsed = (datetime.utcnow() - self.last_sync_time).total_seconds()
        return elapsed >= self.sync_interval_seconds
    
    def sync_positions(
        self,
        internal_positions: Dict,
        exchange_positions: Dict,
    ) -> Dict:
        """Synchronize internal and exchange positions.
        
        Args:
            internal_positions: Internal position state
            exchange_positions: Exchange position state
            
        Returns:
            Sync result with any discrepancies
        """
        self.last_sync_time = datetime.utcnow()
        
        discrepancies = []
        
        # Check all symbols in internal positions
        for symbol, internal_pos in internal_positions.items():
            exchange_pos = exchange_positions.get(symbol, {})
            
            internal_qty = internal_pos.get("quantity", 0)
            exchange_qty = exchange_pos.get("quantity", 0)
            
            if abs(internal_qty - exchange_qty) > 0.0001:  # Small tolerance
                discrepancies.append({
                    "symbol": symbol,
                    "internal_qty": internal_qty,
                    "exchange_qty": exchange_qty,
                    "difference": internal_qty - exchange_qty,
                })
        
        # Check for positions on exchange not in internal
        for symbol, exchange_pos in exchange_positions.items():
            if symbol not in internal_positions:
                discrepancies.append({
                    "symbol": symbol,
                    "internal_qty": 0,
                    "exchange_qty": exchange_pos.get("quantity", 0),
                    "difference": -exchange_pos.get("quantity", 0),
                })
        
        if discrepancies:
            logger.warning(
                "Position discrepancies detected",
                discrepancies=discrepancies,
            )
        else:
            logger.debug("Positions synchronized successfully")
        
        return {
            "synced_at": self.last_sync_time.isoformat(),
            "discrepancies": discrepancies,
            "n_discrepancies": len(discrepancies),
        }
    
    def reconcile(
        self,
        internal_positions: Dict,
        exchange_positions: Dict,
        trust_exchange: bool = True,
    ) -> Dict:
        """Reconcile position differences.
        
        Args:
            internal_positions: Internal position state
            exchange_positions: Exchange position state
            trust_exchange: If True, use exchange as source of truth
            
        Returns:
            Reconciled positions
        """
        if trust_exchange:
            # Use exchange positions as source of truth
            reconciled = exchange_positions.copy()
            logger.info("Reconciled positions using exchange as source of truth")
        else:
            # Keep internal positions, log warning
            reconciled = internal_positions.copy()
            logger.warning("Keeping internal positions despite discrepancies")
        
        return reconciled