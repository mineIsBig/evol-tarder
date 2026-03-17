from typing import Any, Dict, List, Optional
from datetime import datetime
from src.common.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validator for data quality checks."""
    
    @staticmethod
    def validate_price_bar(data: Dict[str, Any]) -> bool:
        """Validate price bar data."""
        required_fields = ["timestamp", "open", "high", "low", "close", "volume"]
        
        for field in required_fields:
            if field not in data:
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Check for null values
        for field in required_fields:
            if data[field] is None:
                logger.warning(f"Null value for field: {field}")
                return False
        
        # Check price consistency
        if data["high"] < data["low"]:
            logger.warning("High price is less than low price")
            return False
        
        if data["close"] < 0 or data["open"] < 0:
            logger.warning("Negative price values")
            return False
        
        return True
    
    @staticmethod
    def validate_funding_data(data: Dict[str, Any]) -> bool:
        """Validate funding rate data."""
        required_fields = ["timestamp", "funding_rate"]
        
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing or null field: {field}")
                return False
        
        return True
    
    @staticmethod
    def validate_oi_data(data: Dict[str, Any]) -> bool:
        """Validate open interest data."""
        required_fields = ["timestamp", "open_interest"]
        
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing or null field: {field}")
                return False
        
        if data["open_interest"] < 0:
            logger.warning("Negative open interest")
            return False
        
        return True
    
    @staticmethod
    def validate_liquidation_data(data: Dict[str, Any]) -> bool:
        """Validate liquidation data."""
        required_fields = ["timestamp", "total_liquidation_usd"]
        
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing or null field: {field}")
                return False
        
        if data["total_liquidation_usd"] < 0:
            logger.warning("Negative liquidation value")
            return False
        
        return True
    
    @staticmethod
    def validate_long_short_data(data: Dict[str, Any]) -> bool:
        """Validate long/short ratio data."""
        required_fields = ["timestamp", "long_short_ratio"]
        
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing or null field: {field}")
                return False
        
        if data["long_short_ratio"] < 0:
            logger.warning("Negative long/short ratio")
            return False
        
        return True
    
    @staticmethod
    def validate_taker_flow_data(data: Dict[str, Any]) -> bool:
        """Validate taker buy/sell flow data."""
        required_fields = ["timestamp", "taker_buy_volume", "taker_sell_volume"]
        
        for field in required_fields:
            if field not in data or data[field] is None:
                logger.warning(f"Missing or null field: {field}")
                return False
        
        if data["taker_buy_volume"] < 0 or data["taker_sell_volume"] < 0:
            logger.warning("Negative taker volume")
            return False
        
        return True
    
    @staticmethod
    def check_data_gaps(
        timestamps: List[datetime],
        expected_interval_minutes: int = 60
    ) -> List[datetime]:
        """Check for gaps in timestamp sequence."""
        if len(timestamps) < 2:
            return []
        
        gaps = []
        sorted_timestamps = sorted(timestamps)
        
        for i in range(1, len(sorted_timestamps)):
            diff = (sorted_timestamps[i] - sorted_timestamps[i-1]).total_seconds() / 60
            if diff > expected_interval_minutes * 1.5:  # Allow 50% tolerance
                gaps.append(sorted_timestamps[i-1])
        
        return gaps
    
    @staticmethod
    def check_outliers(
        values: List[float],
        threshold: float = 3.0
    ) -> List[int]:
        """Check for outliers using z-score method."""
        if len(values) < 3:
            return []
        
        import statistics
        
        mean = statistics.mean(values)
        std = statistics.stdev(values)
        
        if std == 0:
            return []
        
        outliers = []
        for i, value in enumerate(values):
            z_score = abs((value - mean) / std)
            if z_score > threshold:
                outliers.append(i)
        
        return outliers
