"""Data validation for BTC Alpha Engine."""

from typing import List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime

from ..common.types import Bar
from ..common.logging import get_logger


class DataValidator:
    """Validate data quality and integrity."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def validate_bars(self, bars: List[Bar]) -> bool:
        """Validate price bar data."""
        if not bars:
            self.logger.warning("Empty bar data")
            return False
            
        # Check for null values
        for bar in bars:
            if any(getattr(bar, field) is None for field in ["open", "high", "low", "close", "volume"]):
                self.logger.warning(f"Null values found in bar: {bar}")
                return False
                
        # Check for negative prices/volumes
        for bar in bars:
            if bar.open < 0 or bar.high < 0 or bar.low < 0 or bar.close < 0 or bar.volume < 0:
                self.logger.warning(f"Negative values found in bar: {bar}")
                return False
                
        # Check for price consistency
        for bar in bars:
            if bar.low > bar.high:
                self.logger.warning(f"Low > High in bar: {bar}")
                return False
            if bar.open < bar.low or bar.open > bar.high:
                self.logger.warning(f"Open outside range in bar: {bar}")
                return False
            if bar.close < bar.low or bar.close > bar.high:
                self.logger.warning(f"Close outside range in bar: {bar}")
                return False
                
        return True
    
    def validate_derivatives_data(self, data: List[Dict], required_fields: List[str]) -> bool:
        """Validate derivatives data structure."""
        if not data:
            self.logger.warning("Empty derivatives data")
            return False
            
        # Check required fields
        for item in data:
            for field in required_fields:
                if field not in item or item[field] is None:
                    self.logger.warning(f"Missing field {field} in data: {item}")
                    return False
                    
        return True
    
    def detect_gaps(self, timestamps: List[datetime], expected_interval: int) -> List[int]:
        """Detect gaps in timestamp sequence."""
        gaps = []
        for i in range(1, len(timestamps)):
            expected_time = timestamps[i-1] + pd.Timedelta(minutes=expected_interval)
            if timestamps[i] != expected_time:
                gap_minutes = (timestamps[i] - timestamps[i-1]).total_seconds() / 60
                gaps.append((i, gap_minutes))
                
        if gaps:
            self.logger.warning(f"Detected {len(gaps)} gaps in data")
            
        return gaps
