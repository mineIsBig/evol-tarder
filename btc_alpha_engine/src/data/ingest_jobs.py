"""Data ingestion jobs for historical and real-time data."""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

import pandas as pd
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.common.config import get_settings, load_yaml_config
from src.common.logging import get_logger
from src.data.coinglass_client import CoinGlassClient
from src.data.hyperliquid_client import HyperliquidClient
from src.data.resampler import Resampler
from src.data.validators import DataValidator


logger = get_logger(__name__)


class DataIngestionJob:
    """Job for ingesting historical and real-time data."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_yaml_config("data_sources")
        self.coinglass = CoinGlassClient()
        self.hyperliquid = HyperliquidClient()
        self.resampler = Resampler()
        self.validator = DataValidator()
        self.scheduler: Optional[AsyncIOScheduler] = None
    
    async def backfill_historical_data(
        self,
        symbol: str = "BTC",
        days: int = 30,
        interval: str = "1h"
    ) -> Dict[str, Any]:
        """Backfill historical data for the specified number of days."""
        logger.info(f"Starting backfill for {symbol} - {days} days")
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        results = {
            "symbol": symbol,
            "start_time": start_time,
            "end_time": end_time,
            "funding": 0,
            "oi": 0,
            "liquidations": 0,
            "long_short": 0,
            "taker_flow": 0,
            "prices": 0,
        }
        
        try:
            # Fetch CoinGlass data
            funding_data = await self.coinglass.get_funding_ohlc(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["funding"] = len(funding_data)
            
            oi_data = await self.coinglass.get_oi_ohlc(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["oi"] = len(oi_data)
            
            liq_data = await self.coinglass.get_liquidation_history(
                symbol=symbol, start_time=start_time, end_time=end_time
            )
            results["liquidations"] = len(liq_data)
            
            ls_data = await self.coinglass.get_long_short_ratio(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["long_short"] = len(ls_data)
            
            flow_data = await self.coinglass.get_taker_buy_sell(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["taker_flow"] = len(flow_data)
            
            # Fetch Hyperliquid price data
            price_data = await self.hyperliquid.get_candles(
                coin=symbol, interval=interval,
                start_time=int(start_time.timestamp() * 1000),
                end_time=int(end_time.timestamp() * 1000)
            )
            results["prices"] = len(price_data)
            
            logger.info(f"Backfill completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Error during backfill: {e}", exc_info=True)
            raise
    
    async def incremental_refresh(
        self,
        symbol: str = "BTC",
        interval: str = "1h"
    ) -> Dict[str, Any]:
        """Incrementally refresh data with latest records."""
        logger.info(f"Starting incremental refresh for {symbol}")
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=2)  # Get last 2 hours to be safe
        
        results = {
            "symbol": symbol,
            "start_time": start_time,
            "end_time": end_time,
            "funding": 0,
            "oi": 0,
            "liquidations": 0,
            "long_short": 0,
            "taker_flow": 0,
            "prices": 0,
        }
        
        try:
            # Fetch latest data
            funding_data = await self.coinglass.get_funding_ohlc(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["funding"] = len(funding_data)
            
            oi_data = await self.coinglass.get_oi_ohlc(
                symbol=symbol, interval=interval, start_time=start_time, end_time=end_time
            )
            results["oi"] = len(oi_data)
            
            price_data = await self.hyperliquid.get_candles(
                coin=symbol, interval=interval,
                start_time=int(start_time.timestamp() * 1000),
                end_time=int(end_time.timestamp() * 1000)
            )
            results["prices"] = len(price_data)
            
            logger.info(f"Incremental refresh completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Error during incremental refresh: {e}", exc_info=True)
            raise
    
    def start_scheduler(self, interval_minutes: int = 60):
        """Start the background scheduler for incremental updates."""
        if self.scheduler is not None:
            logger.warning("Scheduler already running")
            return
        
        self.scheduler = AsyncIOScheduler()
        
        # Schedule incremental refresh
        self.scheduler.add_job(
            self.incremental_refresh,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id="incremental_refresh",
            replace_existing=True,
        )
        
        self.scheduler.start()
        logger.info(f"Scheduler started with {interval_minutes} minute interval")
    
    def stop_scheduler(self):
        """Stop the background scheduler."""
        if self.scheduler is None:
            logger.warning("Scheduler not running")
            return
        
        self.scheduler.shutdown()
        self.scheduler = None
        logger.info("Scheduler stopped")
    
    async def close(self):
        """Close all clients."""
        await self.coinglass.close()
        await self.hyperliquid.close()
        if self.scheduler:
            self.stop_scheduler()
