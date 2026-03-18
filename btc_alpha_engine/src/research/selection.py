"""Model selection for BTC Alpha Engine."""
from typing import Dict, List, Optional

import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class ModelSelector:
    """Select best models based on performance metrics."""
    
    def __init__(
        self,
        primary_metric: str = "sharpe",
        min_sharpe: float = 0.5,
        min_trades: int = 50,
        max_drawdown: float = -0.2,
    ):
        self.primary_metric = primary_metric
        self.min_sharpe = min_sharpe
        self.min_trades = min_trades
        self.max_drawdown = max_drawdown
    
    def is_eligible(self, metrics: Dict[str, float]) -> bool:
        """Check if model meets minimum criteria.
        
        Args:
            metrics: Performance metrics dictionary
            
        Returns:
            True if model is eligible
        """
        # Check minimum trades
        if metrics.get("trades", 0) < self.min_trades:
            return False
        
        # Check maximum drawdown
        if metrics.get("max_drawdown", 0) < self.max_drawdown:
            return False
        
        # Check minimum Sharpe
        if metrics.get("sharpe", 0) < self.min_sharpe:
            return False
        
        return True
    
    def select_best(
        self,
        candidates: List[Dict],
    ) -> Optional[Dict]:
        """Select best model from candidates.
        
        Args:
            candidates: List of candidate models with metrics
            
        Returns:
            Best candidate or None
        """
        # Filter to eligible candidates
        eligible = [
            c for c in candidates
            if self.is_eligible(c.get("metrics", {}))
        ]
        
        if not eligible:
            logger.warning("No eligible candidates found")
            return None
        
        # Sort by primary metric
        sorted_candidates = sorted(
            eligible,
            key=lambda x: x["metrics"].get(self.primary_metric, -np.inf),
            reverse=True,
        )
        
        best = sorted_candidates[0]
        
        logger.info(
            "Selected best model",
            model_name=best.get("model_name"),
            horizon=best.get("horizon"),
            metric=self.primary_metric,
            value=best["metrics"].get(self.primary_metric),
        )
        
        return best
    
    def rank_models(
        self,
        candidates: List[Dict],
    ) -> List[Dict]:
        """Rank all eligible models.
        
        Args:
            candidates: List of candidate models
            
        Returns:
            Ranked list of eligible models
        """
        eligible = [
            c for c in candidates
            if self.is_eligible(c.get("metrics", {}))
        ]
        
        return sorted(
            eligible,
            key=lambda x: x["metrics"].get(self.primary_metric, -np.inf),
            reverse=True,
        )