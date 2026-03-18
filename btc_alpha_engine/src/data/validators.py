#!/usr/bin/env python3
"""Data validation utilities for BTC Alpha Engine."""
from typing import Dict, List, Any, Optional
from datetime import datetime

from src.common.log_config import get_logger
from src.common.types import MarketData, FundingData, OIData, LiquidationData, LongShortData, TakerFlowData

logger = get_logger(__name__)


def validate_market_data(data: Dict[str, Any]) -> bool:
    """Validate market data structure."""
    required_fields = ["t", "o", "h", "l", "c", "v"]
    return all(field in data for field in required_fields)


def validate_funding_data(data: Dict[str, Any]) -> bool:
    """Validate funding rate data structure."""
    required_fields = ["t", "f", "m", "i", "o"]
    return all(field in data for field in required_fields)


def validate_oi_data(data: Dict[str, Any]) -> bool:
    """Validate open interest data structure."""
    required_fields = ["t", "o", "v", "p"]
    return all(field in data for field in required_fields)


def validate_liquidation_data(data: Dict[str, Any]) -> bool:
    """Validate liquidation data structure."""
    required_fields = ["t", "la", "lu", "sa", "su", "ta", "tu"]
    return all(field in data for field in required_fields)


def validate_long_short_data(data: Dict[str, Any]) -> bool:
    """Validate long/short ratio data structure."""
    required_fields = ["t", "r", "la", "sa", "lp", "sp"]
    return all(field in data for field in required_fields)


def validate_taker_flow_data(data: Dict[str, Any]) -> bool:
    """Validate taker flow data structure."""
    required_fields = ["t", "bv", "sv", "bn", "sn", "br", "sr"]
    return all(field in data for field in required_fields)


def check_data_gaps(timestamps: List[datetime], expected_interval: int = 3600) -> List[tuple]:
    """Check for gaps in timestamp sequence."""
    gaps = []
    for i in range(1, len(timestamps)):
        time_diff = (timestamps[i] - timestamps[i-1]).total_seconds()
        if time_diff > expected_interval * 1.5:  # Allow 50% tolerance
            gaps.append((timestamps[i-1], timestamps[i], time_diff))
    
    if gaps:
        logger.warning(f"Found {len(gaps)} data gaps")
        for start, end, duration in gaps:
            logger.warning(f"Gap from {start} to {end} ({duration}s)")
    
    return gaps


def validate_data_quality(data_list: List[Dict], validator_func, data_type: str) -> Dict[str, Any]:
    """Validate data quality and return statistics."""
    total_records = len(data_list)
    valid_records = 0
    null_counts = {}
    
    for record in data_list:
        if validator_func(record):
            valid_records += 1
            
            # Check for null values
            for key, value in record.items():
                if value is None or (isinstance(value, float) and (value != value)):  # NaN check
                    if key not in null_counts:
                        null_counts[key] = 0
                    null_counts[key] += 1
        
    validity_rate = valid_records / total_records if total_records > 0 else 0
    
    if validity_rate < 0.95:  # Warn if less than 95% valid
        logger.warning(f"{data_type} data quality: {validity_rate:.2%} valid records")
    else:
        logger.info(f"{data_type} data quality: {validity_rate:.2%} valid records")
    
    return {
        "total_records": total_records,
        "valid_records": valid_records,
        "validity_rate": validity_rate,
        "null_counts": null_counts
    }


def normalize_timestamp(timestamp_ms: int) -> datetime:
    """Normalize timestamp to UTC datetime."""
    return datetime.utcfromtimestamp(timestamp_ms / 1000)


def align_to_hour(timestamp: datetime) -> datetime:
    """Align timestamp to the start of the hour."""
    return timestamp.replace(minute=0, second=0, microsecond=0)
