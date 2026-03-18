"""Data ingestion jobs for historical and real-time data."""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from src.common.config import load_settings
from src.common.logging import get_logger
from src.data.coinglass_client import CoinGlassClient
from src.data.hyperliquid_client import HyperliquidClient
from src.data.resampler import Resampler
from src.data.validators import DataValidator


logger = get_logger(__name__)


class DataIngestionJob:
    """Job for ingesting historical and real-time data."""
    
    def __init__(self):
        self.settings = load_settings()
        self.coinglass_client = CoinGlassClient()
        self.hyperliquid_client = HyperliquidClient()
        self.resampler = Resampler()
        self.validator = DataValidator()
    
    async def backfill_historical_data(self, days: int = 30) -> None:
        """Backfill historical data for the specified number of days."""
        logger.info(f"Starting backfill for {days} days of data")
        
        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        # Backfill CoinGlass data
        await self._backfill_coinglass_data(start_time, end_time)
        
        # Backfill Hyperliquid price data
        await self._backfill_hyperliquid_data(start_time, end_time)
        
        logger.info("Backfill completed")
    
    async def _backfill_coinglass_data(self, start_time: datetime, end_time: datetime) -> None:
        """Backfill CoinGlass derivatives data."""
        logger.info("Backfilling CoinGlass data")
        
        # Get funding rate data
        funding_data = await self.coinglass_client.get_funding_ohlc(limit=1000)
        if funding_data:
            logger.info(f"Retrieved {len(funding_data)} funding records")
        
        # Get open interest data
        oi_data = await self.coinglass_client.get_oi_ohlc(limit=1000)
        if oi_data:
            logger.info(f"Retrieved {len(oi_data)} OI records")
        
        # Get liquidation data
        liquidation_data = await self.coinglass_client.get_liquidation_history(limit=1000)
        if liquidation_data:
            logger.info(f"Retrieved {len(liquidation_data)} liquidation records")
        
        # Get long/short ratio data
        long_short_data = await self.coinglass_client.get_long_short_ratio(limit=1000)
        if long_short_data:
            logger.info(f"Retrieved {len(long_short_data)} long/short ratio records")
        
        # Get taker buy/sell data
        taker_flow_data = await self.coinglass_client.get_taker_buy_sell(limit=1000)
        if taker_flow_data:
            logger.info(f"Retrieved {len(taker_flow_data)} taker flow records")
    
    async def _backfill_hyperliquid_data(self, start_time: datetime, end_time: datetime) -> None:
        """Backfill Hyperliquid price data."""
        logger.info("Backfilling Hyperliquid price data")
        
        # Get candle data
        candles = await self.hyperliquid_client.get_candle_snapshot(
            coin="BTC", 
            interval="1h",
            start_time=int(start_time.timestamp()),
            end_time=int(end_time.timestamp())
        )
        
        if candles:
            logger.info(f"Retrieved {len(candles)} price records")
    
    async def incremental_refresh(self) -> None:
        """Incrementally refresh data with latest records."""
        logger.info("Starting incremental data refresh")
        
        # Get latest timestamp from database (mock implementation)
        # In a real implementation, this would query the database
        latest_price_ts = datetime.utcnow() - timedelta(hours=1)
        
        # Calculate time range for refresh
        end_time = datetime.utcnow()
        start_time = latest_price_ts
        
        if start_time >= end_time:
            logger.info("Data is already up to date")
            return
        
        logger.info(f"Refreshing data from {start_time} to {end_time}")
        
        # Refresh CoinGlass data
        await self._refresh_coinglass_data(start_time, end_time)
        
        # Refresh Hyperliquid price data
        await self._refresh_hyperliquid_data(start_time, end_time)
        
        logger.info("Incremental refresh completed")
    
    async def _refresh_coinglass_data(self, start_time: datetime, end_time: datetime) -> None:
        """Refresh CoinGlass data for the time range."""
        # Calculate number of hours in the range
        hours = int((end_time - start_time).total_seconds() / 3600)
        
        # Get funding rate data
        funding_data = await self.coinglass_client.get_funding_ohlc(limit=hours)
        if funding_data:
            logger.info(f"Refreshed {len(funding_data)} funding records")
        
        # Get open interest data
        oi_data = await self.coinglass_client.get_oi_ohlc(limit=hours)
        if oi_data:
            logger.info(f"Refreshed {len(oi_data)} OI records")
        
        # Get liquidation data
        liquidation_data = await self.coinglass_client.get_liquidation_history(limit=hours)
        if liquidation_data:
            logger.info(f"Refreshed {len(liquidation_data)} liquidation records")
        
        # Get long/short ratio data
        long_short_data = await self.coinglass_client.get_long_short_ratio(limit=hours)
        if long_short_data:
            logger.info(f"Refreshed {len(long_short_data)} long/short ratio records")
        
        # Get taker buy/sell data
        taker_flow_data = await self.coinglass_client.get_taker_buy_sell(limit=hours)
        if taker_flow_data:
            logger.info(f"Refreshed {len(taker_flow_data)} taker flow records")
    
    async def _refresh_hyperliquid_data(self, start_time: datetime, end_time: datetime) -> None:
        """Refresh Hyperliquid price data for the time range."""
        candles = await self.hyperliquid_client.get_candle_snapshot(
            coin="BTC", 
            interval="1h",
            start_time=int(start_time.timestamp()),
            end_time=int(end_time.timestamp())
        )
        
        if candles:
            logger.info(f"Refreshed {len(candles)} price records")
    
    async def close(self):
        """Close all clients."""
        await self.coinglass_client.close()
        await self.hyperliquid_client.close()
