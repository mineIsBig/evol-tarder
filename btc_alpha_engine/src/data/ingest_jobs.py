# src/data/ingest_jobs.py
"""Data ingestion jobs for BTC Alpha Engine."""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd

from src.common.config import load_settings
from src.common.logging import get_logger
from src.data.coinglass_client import CoinGlassClient
from src.data.hyperliquid_client import HyperliquidClient
from src.data.validators import DataValidator
from src.data.resampler import DataResampler

logger = get_logger(__name__)


class DataIngestionJob:
    """Job for ingesting historical and real-time data."""
    
    def __init__(self):
        self.settings = load_settings()
        self.coinglass_client = CoinGlassClient()
        self.hyperliquid_client = HyperliquidClient()
        self.validator = DataValidator()
        self.resampler = DataResampler()
    
    async def backfill_historical_data(self, days: int = 30, symbol: str = "BTC") -> None:
        """Backfill historical data for the specified number of days."""
        logger.info(f"Starting backfill for {days} days of {symbol} data")
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        try:
            # Backfill CoinGlass data
            await self._backfill_coinglass_data(symbol, start_time, end_time)
            
            # Backfill Hyperliquid price data
            await self._backfill_hyperliquid_data(symbol, start_time, end_time)
            
            logger.info("Backfill completed successfully")
        except Exception as e:
            logger.error(f"Backfill failed: {str(e)}")
            raise
    
    async def _backfill_coinglass_data(self, symbol: str, 
                                      start_time: datetime, 
                                      end_time: datetime) -> None:
        """Backfill CoinGlass derivatives data."""
        logger.info(f"Backfilling CoinGlass data for {symbol}")
        
        try:
            # Get funding rate data
            funding_data = await self.coinglass_client.get_funding_ohlc(symbol, limit=1000)
            if funding_data:
                logger.info(f"Retrieved {len(funding_data)} funding records")
                # TODO: Save to database
            
            # Get open interest data
            oi_data = await self.coinglass_client.get_oi_ohlc(symbol, limit=1000)
            if oi_data:
                logger.info(f"Retrieved {len(oi_data)} OI records")
            
            # Get liquidation data
            liquidation_data = await self.coinglass_client.get_liquidation_history(symbol, limit=1000)
            if liquidation_data:
                logger.info(f"Retrieved {len(liquidation_data)} liquidation records")
            
            # Get long/short ratio data
            long_short_data = await self.coinglass_client.get_long_short_ratio(symbol, limit=1000)
            if long_short_data:
                logger.info(f"Retrieved {len(long_short_data)} long/short records")
            
            # Get taker buy/sell data
            taker_flow_data = await self.coinglass_client.get_taker_buy_sell(symbol, limit=1000)
            if taker_flow_data:
                logger.info(f"Retrieved {len(taker_flow_data)} taker flow records")
                
        except Exception as e:
            logger.error(f"Error backfilling CoinGlass data: {str(e)}")
            raise
    
    async def _backfill_hyperliquid_data(self, symbol: str,
                                        start_time: datetime,
                                        end_time: datetime) -> None:
        """Backfill Hyperliquid price data."""
        logger.info(f"Backfilling Hyperliquid price data for {symbol}")
        
        try:
            candles = await self.hyperliquid_client.get_candle_snapshot(
                coin=symbol,
                interval="1h",
                start_time=int(start_time.timestamp()),
                end_time=int(end_time.timestamp())
            )
            
            if candles:
                logger.info(f"Retrieved {len(candles)} price candles")
                # TODO: Save to database
                
        except Exception as e:
            logger.error(f"Error backfilling Hyperliquid data: {str(e)}")
            raise
    
    async def incremental_refresh(self, symbol: str = "BTC") -> None:
        """Incrementally refresh data with latest records."""
        logger.info(f"Starting incremental data refresh for {symbol}")
        
        try:
            # Get latest data from all sources
            latest_data = await self.coinglass_client.get_all_derivatives_data(symbol, limit=100)
            
            for data_type, data in latest_data.items():
                if data:
                    logger.info(f"Retrieved {len(data)} {data_type} records")
            
            # Get latest price data
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=24)
            
            candles = await self.hyperliquid_client.get_candle_snapshot(
                coin=symbol,
                interval="1h",
                start_time=int(start_time.timestamp()),
                end_time=int(end_time.timestamp())
            )
            
            if candles:
                logger.info(f"Retrieved {len(candles)} price candles in incremental refresh")
            
            logger.info("Incremental refresh completed")
            
        except Exception as e:
            logger.error(f"Incremental refresh failed: {str(e)}")
            raise
    
    async def close(self):
        """Close all clients."""
        await self.coinglass_client.close()
        await self.hyperliquid_client.close()


class ScheduledIngestionJob:
    """Scheduled job for regular data ingestion."""
    
    def __init__(self):
        self.ingestion_job = DataIngestionJob()
        self.running = False
    
    async def run_hourly_refresh(self, symbol: str = "BTC"):
        """Run hourly data refresh."""
        logger.info("Running scheduled hourly refresh")
        await self.ingestion_job.incremental_refresh(symbol)
    
    async def run_daily_backfill(self, symbol: str = "BTC", days: int = 7):
        """Run daily backfill for recent data."""
        logger.info(f"Running scheduled daily backfill for {days} days")
        await self.ingestion_job.backfill_historical_data(days, symbol)
    
    async def start_scheduler(self):
        """Start the scheduled job runner."""
        self.running = True
        logger.info("Starting scheduled ingestion job")
        
        while self.running:
            try:
                # Hourly refresh
                await self.run_hourly_refresh()
                
                # Wait 1 hour
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error(f"Scheduled job error: {str(e)}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    def stop_scheduler(self):
        """Stop the scheduled job runner."""
        self.running = False
        logger.info("Stopping scheduled ingestion job")
    
    async def close(self):
        """Cleanup resources."""
        await self.ingestion_job.close()
