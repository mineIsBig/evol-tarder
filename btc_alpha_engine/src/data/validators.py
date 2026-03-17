import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def validate_data_quality(data: List[Dict], data_type: str) -> bool:
    """Validate data quality for different data types."""
    if not data:
        logger.warning(f"No data provided for {data_type} validation")
        return False
    
    try:
        # Basic checks
        if len(data) == 0:
            logger.warning(f"Empty data array for {data_type}")
            return False
            
        # Check for required fields based on data type
        required_fields = _get_required_fields(data_type)
        if not required_fields:
            logger.warning(f"Unknown data type: {data_type}")
            return False
            
        # Check each record
        for i, record in enumerate(data):
            for field in required_fields:
                if field not in record or record[field] is None:
                    logger.warning(f"Missing required field {field} in {data_type} record {i}")
                    return False
                    
        # Check timestamp continuity for time series data
        if not _validate_timestamp_continuity(data):
            logger.warning(f"Timestamp continuity check failed for {data_type}")
            return False
            
        # Data type specific validations
        if data_type == "funding":
            return _validate_funding_data(data)
        elif data_type == "oi":
            return _validate_oi_data(data)
        elif data_type == "liquidation":
            return _validate_liquidation_data(data)
        elif data_type == "long_short":
            return _validate_long_short_data(data)
        elif data_type == "taker_flow":
            return _validate_taker_flow_data(data)
        else:
            logger.warning(f"No specific validation for data type: {data_type}")
            return True
            
    except Exception as e:
        logger.error(f"Error validating {data_type} data: {e}")
        return False


def _get_required_fields(data_type: str) -> List[str]:
    """Get required fields for each data type."""
    field_map = {
        "funding": ["timestamp", "rate"],
        "oi": ["timestamp", "openInterest"],
        "liquidation": ["timestamp", "longLiquidations", "shortLiquidations"],
        "long_short": ["timestamp", "longRatio", "shortRatio"],
        "taker_flow": ["timestamp", "buyVolume", "sellVolume"]
    }
    return field_map.get(data_type, [])


def _validate_timestamp_continuity(data: List[Dict]) -> bool:
    """Validate that timestamps are reasonably continuous."""
    if len(data) < 2:
        return True
        
    timestamps = [int(record["timestamp"]) for record in data]
    timestamps.sort()
    
    # Check for large gaps (more than 2 hours for hourly data)
    for i in range(1, len(timestamps)):
        gap_hours = (timestamps[i] - timestamps[i-1]) / (1000 * 3600)  # Convert ms to hours
        if gap_hours > 2:
            logger.warning(f"Large timestamp gap detected: {gap_hours} hours")
            # This is not necessarily fatal, just a warning
            
    return True


def _validate_funding_data(data: List[Dict]) -> bool:
    """Validate funding rate data."""
    rates = [abs(float(record["rate"])) for record in data if "rate" in record]
    if rates:
        max_rate = max(rates)
        if max_rate > 0.01:  # 1% seems extremely high for funding rates
            logger.warning(f"Unusually high funding rate detected: {max_rate}")
            # Not necessarily invalid, but worth noting
    return True


def _validate_oi_data(data: List[Dict]) -> bool:
    """Validate open interest data."""
    ois = [float(record["openInterest"]) for record in data if "openInterest" in record]
    if any(oi < 0 for oi in ois):
        logger.error("Negative open interest values found")
        return False
    return True


def _validate_liquidation_data(data: List[Dict]) -> bool:
    """Validate liquidation data."""
    for record in data:
        long_liq = float(record.get("longLiquidations", 0))
        short_liq = float(record.get("shortLiquidations", 0))
        if long_liq < 0 or short_liq < 0:
            logger.error("Negative liquidation values found")
            return False
    return True


def _validate_long_short_data(data: List[Dict]) -> bool:
    """Validate long/short ratio data."""
    for record in data:
        long_ratio = float(record.get("longRatio", 0))
        short_ratio = float(record.get("shortRatio", 0))
        if long_ratio < 0 or short_ratio < 0:
            logger.error("Negative ratio values found")
            return False
        if abs((long_ratio + short_ratio) - 1.0) > 0.01:  # Allow small floating point errors
            logger.warning(f"Long/short ratios don't sum to 1.0: {long_ratio + short_ratio}")
    return True


def _validate_taker_flow_data(data: List[Dict]) -> bool:
    """Validate taker flow data."""
    for record in data:
        buy_vol = float(record.get("buyVolume", 0))
        sell_vol = float(record.get("sellVolume", 0))
        if buy_vol < 0 or sell_vol < 0:
            logger.error("Negative volume values found")
            return False
    return True
