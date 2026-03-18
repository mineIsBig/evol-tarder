"""Data ingestion jobs for BTC Alpha Engine."""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger, DataLogger
from src.data.coinglass_client import CoinGlassClient
from src.data.hyperliquid_client import HyperliquidClient
from src.data.validators import DataValidator, validate_dataframe
from src.data.resampler import DataResampler, resample_to_hourly

logger = get_logger(__name__)
data_logger = DataLogger()


class DataIngestionJob:
    """Job for ingesting historical and real-time data."""
    
    def __init__(self):
        self.settings = get_settings()
        self.coinglass_client = CoinGlassClient()
        self.hyperliquid_client = HyperliquidClient()
        self.validator = DataValidator()
        self.resampler = DataResampler("1h")
    
    async def backfill_historical_data(self, days: int = 30, symbol: str = "BTC") -> None:
        """Backfill historical data for the specified number of days.
        
        Args:
            days: Number of days to backfill
            symbol: Trading symbol
        """
        logger.info(f"Starting backfill for {days} days of data for {symbol}")
        data_logger.log_ingestion_start(
            source="historical_backfill",
            start_time=(datetime.utcnow() - timedelta(days=days)).isoformat(),
            end_time=datetime.utcnow().isoformat()
        )
        
        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        try:
            # Backfill CoinGlass data
            await self._backfill_coinglass_data(start_time, end_time, symbol)
            
            # Backfill Hyperliquid price data
            await self._backfill_hyperliquid_data(start_time, end_time, symbol)
            
            logger.info("Backfill completed successfully")
            data_logger.log_ingestion_complete("historical_backfill", days * 24)
        
        except Exception as e:
            logger.error(f"Backfill failed: {str(e)}")
            raise
    
    async def _backfill_coinglass_data(self, start_time: datetime, end_time: datetime, 
                                       symbol: str = "BTC") -> None:
        """Backfill CoinGlass derivatives data.
        
        Args:
            start_time: Start time
            end_time: End time
            symbol: Trading symbol
        """
        logger.info("Backfilling CoinGlass data")
        
        # Get funding rate data
        try:
            funding_data = self.coinglass_client.get_funding_ohlc(
                symbol=symbol, 
                start_time=start_time,
                end_time=end_time,
                limit=1000
            )
            if funding_data:
                df = pd.DataFrame([d.dict() for d in funding_data])
                is_valid, report = validate_dataframe(df, "funding", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "funding")
                    await self._save_funding_data(df_resampled)
                else:
                    data_logger.log_validation_error("funding", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill funding data: {str(e)}")
        
        # Get open interest data
        try:
            oi_data = self.coinglass_client.get_oi_ohlc(
                symbol=symbol,
                start_time=start_time,
                end_time=end_time,
                limit=1000
            )
            if oi_data:
                df = pd.DataFrame([d.dict() for d in oi_data])
                is_valid, report = validate_dataframe(df, "oi", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "oi")
                    await self._save_oi_data(df_resampled)
                else:
                    data_logger.log_validation_error("oi", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill OI data: {str(e)}")
        
        # Get liquidation data
        try:
            liquidation_data = self.coinglass_client.get_liquidation_history(
                symbol=symbol,
                start_time=start_time,
                end_time=end_time,
                limit=1000
            )
            if liquidation_data:
                df = pd.DataFrame([d.dict() for d in liquidation_data])
                is_valid, report = validate_dataframe(df, "liquidation", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "liquidation")
                    await self._save_liquidation_data(df_resampled)
                else:
                    data_logger.log_validation_error("liquidation", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill liquidation data: {str(e)}")
        
        # Get long/short ratio data
        try:
            long_short_data = self.coinglass_client.get_long_short_ratio(
                symbol=symbol,
                start_time=start_time,
                end_time=end_time,
                limit=1000
            )
            if long_short_data:
                df = pd.DataFrame([d.dict() for d in long_short_data])
                is_valid, report = validate_dataframe(df, "long_short", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "long_short")
                    await self._save_long_short_data(df_resampled)
                else:
                    data_logger.log_validation_error("long_short", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill long/short data: {str(e)}")
        
        # Get taker buy/sell data
        try:
            taker_flow_data = self.coinglass_client.get_taker_buy_sell(
                symbol=symbol,
                start_time=start_time,
                end_time=end_time,
                limit=1000
            )
            if taker_flow_data:
                df = pd.DataFrame([d.dict() for d in taker_flow_data])
                is_valid, report = validate_dataframe(df, "taker_flow", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "taker_flow")
                    await self._save_taker_flow_data(df_resampled)
                else:
                    data_logger.log_validation_error("taker_flow", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill taker flow data: {str(e)}")
    
    async def _backfill_hyperliquid_data(self, start_time: datetime, end_time: datetime,
                                          symbol: str = "BTC") -> None:
        """Backfill Hyperliquid price data.
        
        Args:
            start_time: Start time
            end_time: End time
            symbol: Trading symbol
        """
        logger.info("Backfilling Hyperliquid price data")
        
        try:
            candles = self.hyperliquid_client.get_candle_snapshot(
                coin=symbol, 
                interval="1h",
                start_time=int(start_time.timestamp()),
                end_time=int(end_time.timestamp())
            )
            
            if candles:
                df = pd.DataFrame([d.dict() for d in candles])
                is_valid, report = validate_dataframe(df, "price", symbol)
                if is_valid:
                    df_resampled = resample_to_hourly(df, "price")
                    await self._save_price_data(df_resampled)
                else:
                    data_logger.log_validation_error("price", str(report["errors"]))
        except Exception as e:
            logger.error(f"Failed to backfill price data: {str(e)}")
    
    async def _save_funding_data(self, df: pd.DataFrame) -> None:
        """Save funding rate data to database.
        
        Args:
            df: DataFrame with funding data
        """
        # TODO: Implement database save
        # This would use SQLAlchemy to insert into cg_funding_1h table
        logger.info(f"Would save {len(df)} funding records to database")
    
    async def _save_oi_data(self, df: pd.DataFrame) -> None:
        """Save open interest data to database.
        
        Args:
            df: DataFrame with OI data
        """
        logger.info(f"Would save {len(df)} OI records to database")
    
    async def _save_liquidation_data(self, df: pd.DataFrame) -> None:
        """Save liquidation data to database.
        
        Args:
            df: DataFrame with liquidation data
        """
        logger.info(f"Would save {len(df)} liquidation records to database")
    
    async def _save_long_short_data(self, df: pd.DataFrame) -> None:
        """Save long/short ratio data to database.
        
        Args:
            df: DataFrame with long/short data
        """
        logger.info(f"Would save {len(df)} long/short ratio records to database")
    
    async def _save_taker_flow_data(self, df: pd.DataFrame) -> None:
        """Save taker flow data to database.
        
        Args:
            df: DataFrame with taker flow data
        """
        logger.info(f"Would save {len(df)} taker flow records to database")
    
    async def _save_price_data(self, df: pd.DataFrame) -> None:
        """Save price data to database.
        
        Args:
            df: DataFrame with price data
        """
        logger.info(f"Would save {len(df)} price records to database")
    
    async def incremental_refresh(self, symbol: str = "BTC") -> None:
        """Incrementally refresh data with latest records.
        
        Args:
            symbol: Trading symbol
        """
        logger.info("Starting incremental data refresh")
        
        # Get latest timestamp from database
        # TODO: Query database for latest timestamp
        latest_timestamp = datetime.utcnow() - timedelta(days=1)
        
        end_time = datetime.utcnow()
        start_time = latest_timestamp
        
        if start_time >= end_time:
            logger.info("Data is already up to date")
            return
        
        logger.info(f"Refreshing data from {start_time} to {end_time}")
        
        # Refresh CoinGlass data
        await self._backfill_coinglass_data(start_time, end_time, symbol)
        
        # Refresh Hyperliquid price data
        await self._backfill_hyperliquid_data(start_time, end_time, symbol)
        
        logger.info("Incremental refresh completed")
    
    async def run_scheduled_ingestion(self, interval_minutes: int = 60) -> None:
        """Run scheduled data ingestion.
        
        Args:
            interval_minutes: Interval between ingestion runs
        """
        logger.info(f"Starting scheduled ingestion every {interval_minutes} minutes")
        
        while True:
            try:
                await self.incremental_refresh()
                await asyncio.sleep(interval_minutes * 60)
            except Exception as e:
                logger.error(f"Scheduled ingestion error: {str(e)}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    def close(self) -> None:
        """Close all clients."""
        self.coinglass_client.close()
        self.hyperliquid_client.close()


class DataBackfillJob:
    """Standalone job for backfilling historical data."""
    
    def __init__(self):
        self.ingestion = DataIngestionJob()
    
    async def run(self, days: int = 30, symbol: str = "BTC") -> None:
        """Run backfill job.
        
        Args:
            days: Number of days to backfill
            symbol: Trading symbol
        """
        try:
            await self.ingestion.backfill_historical_data(days, symbol)
        finally:
            self.ingestion.close()
    
    def run_sync(self, days: int = 30, symbol: str = "BTC") -> None:
        """Run backfill job synchronously.
        
        Args:
            days: Number of days to backfill
            symbol: Trading symbol
        """
        asyncio.run(self.run(days, symbol))


class DataRefreshJob:
    """Standalone job for incremental data refresh."""
    
    def __init__(self):
        self.ingestion = DataIngestionJob()
    
    async def run(self, symbol: str = "BTC") -> None:
        """Run refresh job.
        
        Args:
            symbol: Trading symbol
        """
        try:
            await self.ingestion.incremental_refresh(symbol)
        finally:
            self.ingestion.close()
    
    def run_sync(self, symbol: str = "BTC") -> None:
        """Run refresh job synchronously.
        
        Args:
            symbol: Trading symbol
        """
        asyncio.run(self.run(symbol))