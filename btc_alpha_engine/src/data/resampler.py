import pandas as pd
import numpy as np
from datetime import datetime, timezone
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


def align_to_hourly_utc(data: List[Dict], timestamp_field: str = "timestamp") -> List[Dict]:
    """Align data to hourly UTC timestamps."""
    if not data:
        return []
        
    try:
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame(data)
        
        # Convert timestamp to datetime
        if timestamp_field in df.columns:
            # Assume timestamp is in milliseconds
            df['datetime'] = pd.to_datetime(df[timestamp_field], unit='ms', utc=True)
            # Align to hour start
            df['hour_aligned'] = df['datetime'].dt.floor('H')
            
            # Group by hour and aggregate
            hourly_data = df.groupby('hour_aligned').agg(_get_aggregation_rules()).reset_index()
            
            # Convert back to list of dicts
            result = []
            for _, row in hourly_data.iterrows():
                record = row.to_dict()
                # Convert datetime back to timestamp
                record[timestamp_field] = int(record['hour_aligned'].timestamp() * 1000)
                del record['hour_aligned']
                # Convert NaN to None
                for key, value in record.items():
                    if pd.isna(value):
                        record[key] = None
                result.append(record)
                
            logger.info(f"Aligned {len(data)} records to {len(result)} hourly records")
            return result
        else:
            logger.warning(f"Timestamp field {timestamp_field} not found in data")
            return data
            
    except Exception as e:
        logger.error(f"Error aligning data to hourly UTC: {e}")
        return data


def _get_aggregation_rules() -> Dict[str, str]:
    """Get aggregation rules for different fields."""
    # Default rules - can be customized based on data types
    return {
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum',
        'rate': 'mean',
        'openInterest': 'last',
        'longLiquidations': 'sum',
        'shortLiquidations': 'sum',
        'longRatio': 'mean',
        'shortRatio': 'mean',
        'buyVolume': 'sum',
        'sellVolume': 'sum',
        'buyRatio': 'mean',
        'sellRatio': 'mean'
    }


def resample_time_series(data: List[Dict], source_frequency: str, 
                       target_frequency: str = "1H") -> List[Dict]:
    """Resample time series data from one frequency to another."""
    if not data:
        return []
        
    try:
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Find timestamp column
        timestamp_col = None
        for col in df.columns:
            if 'time' in col.lower() or 'date' in col.lower():
                timestamp_col = col
                break
                
        if not timestamp_col:
            logger.warning("No timestamp column found for resampling")
            return data
            
        # Set index and convert to datetime
        df = df.set_index(pd.to_datetime(df[timestamp_col], unit='ms', utc=True))
        
        # Resample
        resampled = df.resample(target_frequency).agg(_get_aggregation_rules())
        
        # Convert back to list
        result = []
        for timestamp, row in resampled.iterrows():
            record = row.to_dict()
            record[timestamp_col] = int(timestamp.timestamp() * 1000)
            # Convert NaN to None
            for key, value in record.items():
                if pd.isna(value):
                    record[key] = None
            result.append(record)
            
        logger.info(f"Resampled {len(data)} records from {source_frequency} to {target_frequency}: {len(result)} records")
        return result
        
    except Exception as e:
        logger.error(f"Error resampling time series: {e}")
        return data
