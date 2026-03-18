import pandas as pd
import numpy as np
from typing import Dict, List, Any


def validate_data_integrity(df: pd.DataFrame, required_columns: List[str]) -> Dict[str, Any]:
    """Validate data integrity for market data.
    
    Args:
        df: DataFrame with market data
        required_columns: List of required column names
    
    Returns:
        Dictionary with validation results
    """
    results = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "stats": {}
    }
    
    # Check for required columns
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        results["valid"] = False
        results["errors"].append(f"Missing required columns: {missing_cols}")
    
    # Check for null values
    null_counts = df.isnull().sum()
    if null_counts.sum() > 0:
        results["warnings"].append(f"Null values found: {null_counts[null_counts > 0].to_dict()}")
    
    # Check for duplicates
    duplicate_count = df.duplicated().sum()
    if duplicate_count > 0:
        results["warnings"].append(f"{duplicate_count} duplicate rows found")
    
    # Check data types
    if "timestamp" in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df["timestamp"]):
            results["warnings"].append("Timestamp column is not datetime type")
    
    # Basic statistics
    results["stats"] = {
        "row_count": len(df),
        "column_count": len(df.columns),
        "date_range": {
            "start": df["timestamp"].min() if "timestamp" in df.columns else None,
            "end": df["timestamp"].max() if "timestamp" in df.columns else None
        }
    }
    
    return results


def validate_price_data(df: pd.DataFrame) -> Dict[str, Any]:
    """Validate price data specifically.
    
    Args:
        df: DataFrame with price data (OHLCV format)
    
    Returns:
        Validation results
    """
    required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
    results = validate_data_integrity(df, required_columns)
    
    if results["valid"]:
        # Additional price-specific validations
        negative_prices = (df[["open", "high", "low", "close"]] < 0).sum().sum()
        if negative_prices > 0:
            results["valid"] = False
            results["errors"].append(f"{negative_prices} negative price values found")
        
        # Check high/low relationships
        invalid_hl = (df["high"] < df["low"]).sum()
        if invalid_hl > 0:
            results["valid"] = False
            results["errors"].append(f"{invalid_hl} rows where high < low")
        
        # Check open/close within high/low bounds
        invalid_oc = ((df["open"] > df["high"]) | (df["open"] < df["low"]) |
                     (df["close"] > df["high"]) | (df["close"] < df["low"])).sum()
        if invalid_oc > 0:
            results["warnings"].append(f"{invalid_oc} rows where open/close outside high/low bounds")
    
    return results


def validate_derivatives_data(df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
    """Validate derivatives data.
    
    Args:
        df: DataFrame with derivatives data
        data_type: Type of derivatives data ('funding', 'oi', 'liquidation', 'long_short', 'taker_flow')
    
    Returns:
        Validation results
    """
    type_validators = {
        "funding": ["timestamp", "funding_rate"],
        "oi": ["timestamp", "open_interest"],
        "liquidation": ["timestamp", "long_liquidation", "short_liquidation"],
        "long_short": ["timestamp", "long_short_ratio"],
        "taker_flow": ["timestamp", "buy_volume", "sell_volume"]
    }
    
    if data_type not in type_validators:
        return {
            "valid": False,
            "errors": [f"Unknown data type: {data_type}"],
            "warnings": [],
            "stats": {}
        }
    
    required_columns = type_validators[data_type]
    results = validate_data_integrity(df, required_columns)
    
    if results["valid"]:
        # Additional type-specific validations
        if data_type == "funding":
            # Funding rates are typically small percentages
            extreme_rates = (abs(df["funding_rate"]) > 0.01).sum()  # > 1%
            if extreme_rates > 0:
                results["warnings"].append(f"{extreme_rates} extreme funding rates (>1%) found")
        
        elif data_type == "liquidation":
            negative_liquidations = (df[["long_liquidation", "short_liquidation"]] < 0).sum().sum()
            if negative_liquidations > 0:
                results["valid"] = False
                results["errors"].append(f"{negative_liquidations} negative liquidation values found")
    
    return results
