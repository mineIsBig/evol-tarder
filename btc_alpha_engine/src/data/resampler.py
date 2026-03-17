from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pandas as pd
from src.common.logging import get_logger

logger = get_logger(__name__)


class DataResampler:
    """Resample data to hourly UTC timestamps."""
    
    @staticmethod
    def resample_to_hourly(
        data: List[Dict[str, Any]],
        timestamp_field: str = "timestamp",
        value_fields: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Resample data to hourly intervals aligned to UTC."""
        if not data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Ensure timestamp is datetime
        if timestamp_field in df.columns:
            df[timestamp_field] = pd.to_datetime(df[timestamp_field])
            df.set_index(timestamp_field, inplace=True)
        
        # Resample to hourly
        if value_fields:
            df = df[value_fields]
        
        # Floor to hour
        df.index = df.index.floor("H")
        
        # Remove duplicates (keep last)
        df = df[~df.index.duplicated(keep="last")]
        
        # Reindex to fill gaps
        if len(df) > 0:
            full_range = pd.date_range(
                start=df.index.min(),
                end=df.index.max(),
                freq="H"
            )
            df = df.reindex(full_range)
        
        return df
    
    @staticmethod
    def align_dataframes(
        dataframes: Dict[str, pd.DataFrame],
        timestamp_field: str = "timestamp"
    ) -> pd.DataFrame:
        """Align multiple dataframes to common hourly timestamps."""
        if not dataframes:
            return pd.DataFrame()
        
        # Find common time range
        min_times = [df.index.min() for df in dataframes.values() if not df.empty]
        max_times = [df.index.max() for df in dataframes.values() if not df.empty]
        
        if not min_times or not max_times:
            return pd.DataFrame()
        
        start_time = max(min_times)
        end_time = min(max_times)
        
        # Create common index
        common_index = pd.date_range(start=start_time, end=end_time, freq="H")
        
        # Join all dataframes
        result = pd.DataFrame(index=common_index)
        
        for name, df in dataframes.items():
            if not df.empty:
                # Prefix columns with source name
                df_copy = df.copy()
                df_copy.columns = [f"{name}_{col}" for col in df_copy.columns]
                result = result.join(df_copy, how="left")
        
        return result
    
    @staticmethod
    def fill_missing_values(
        df: pd.DataFrame,
        method: str = "ffill",
        limit: int = 3
    ) -> pd.DataFrame:
        """Fill missing values in dataframe."""
        if df.empty:
            return df
        
        if method == "ffill":
            df = df.fillna(method="ffill", limit=limit)
        elif method == "bfill":
            df = df.fillna(method="bfill", limit=limit)
        elif method == "interpolate":
            df = df.interpolate(method="linear", limit=limit)
        elif method == "zero":
            df = df.fillna(0)
        
        return df
    
    @staticmethod
    def validate_alignment(df: pd.DataFrame) -> bool:
        """Validate that dataframe has proper hourly alignment."""
        if df.empty:
            return True
        
        # Check index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            logger.error("Index is not DatetimeIndex")
            return False
        
        # Check all timestamps are on the hour
        if not all(df.index.minute == 0):
            logger.error("Not all timestamps are on the hour")
            return False
        
        # Check for gaps
        expected_freq = pd.infer_freq(df.index)
        if expected_freq != "H":
            logger.warning(f"Expected hourly frequency, got {expected_freq}")
        
        return True
