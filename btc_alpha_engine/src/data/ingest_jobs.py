"""Data ingestion jobs for historical and real-time data."""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.data.coinglass_client import CoinGlassClient
from src.data.hyperliquid_client import HyperliquidClient
from src.data.resampler import Resampler
from src.data.validators import DataValidator

logger = get_logger(__name__)


class DataIngestionJob:
    """Base class for data ingestion jobs."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()
        self.coinglass_client = CoinGlassClient()
        self.hyperliquid_client = HyperliquidClient()
        self.resampler = Resampler()
        self.validator = DataValidator()
        self.scheduler = BackgroundScheduler()
        
    def start_scheduler(self):
        """Start the background scheduler for incremental updates."""
        logger.info("Starting data ingestion scheduler")
        
        # Schedule hourly data updates
        self.scheduler.add_job(
            func=self.ingest_hourly_data,
            trigger=IntervalTrigger(hours=1),
            id="hourly_data_ingestion",
            replace_existing=True,
        )
        
        # Schedule daily data backfill
        self.scheduler.add_job(
            func=self.backfill_daily_data,
            trigger=IntervalTrigger(hours=24),
            id="daily_data_backfill",
            replace_existing=True,
        )
        
        self.scheduler.start()
    
    def stop_scheduler(self):
        """Stop the background scheduler."""
        logger.info("Stopping data ingestion scheduler")
        self.scheduler.shutdown()
    
    def ingest_hourly_data(self):
        """Ingest the latest hour of data."""
        logger.info("Starting hourly data ingestion")
        
        try:
            # Get current time and 1 hour ago
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=1)
            
            # Ingest CoinGlass data
            self._ingest_coinglass_hourly(start_time, end_time)
            
            # Ingest Hyperliquid price data
            self._ingest_hyperliquid_hourly(start_time, end_time)
            
            logger.info("Hourly data ingestion completed successfully")
            
        except Exception as e:
            logger.error("Error in hourly data ingestion", error=str(e))
    
    def backfill_daily_data(self):
        """Backfill the last 24 hours of data."""
        logger.info("Starting daily data backfill")
        
        try:
            # Get current time and 24 hours ago
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=24)
            
            # Backfill CoinGlass data
            self._ingest_coinglass_hourly(start_time, end_time)
            
            # Backfill Hyperliquid price data
            self._ingest_hyperliquid_hourly(start_time, end_time)
            
            logger.info("Daily data backfill completed successfully")
            
        except Exception as e:
            logger.error("Error in daily data backfill", error=str(e))
    
    def _ingest_coinglass_hourly(self, start_time: datetime, end_time: datetime):
        """Ingest CoinGlass data for the given time range."""
        logger.info(f"Ingesting CoinGlass data from {start_time} to {end_time}")
        
        # Get data from CoinGlass
        funding_data = self.coinglass_client.get_funding_ohlc(
            symbol="BTC", interval="1h", start_time=start_time, end_time=end_time
        )
        
        oi_data = self.coinglass_client.get_oi_ohlc(
            symbol="BTC", interval="1h", start_time=start_time, end_time=end_time
        )
        
        liquidation_data = self.coinglass_client.get_liquidation_history(
            symbol="BTC", start_time=start_time, end_time=end_time
        )
        
        long_short_data = self.coinglass_client.get_long_short_ratio(
            symbol="BTC", interval="1h", start_time=start_time, end_time=end_time
        )
        
        taker_flow_data = self.coinglass_client.get_taker_buy_sell(
            symbol="BTC", interval="1h", start_time=start_time, end_time=end_time
        )
        
        # Convert to DataFrames
        funding_df = pd.DataFrame([d.to_dict() for d in funding_data]) if funding_data else pd.DataFrame()
        oi_df = pd.DataFrame([d.to_dict() for d in oi_data]) if oi_data else pd.DataFrame()
        liquidation_df = pd.DataFrame([d.to_dict() for d in liquidation_data]) if liquidation_data else pd.DataFrame()
        long_short_df = pd.DataFrame([d.to_dict() for d in long_short_data]) if long_short_data else pd.DataFrame()
        taker_flow_df = pd.DataFrame([d.to_dict() for d in taker_flow_data]) if taker_flow_data else pd.DataFrame()
        
        # Resample data to hourly UTC
        if not funding_df.empty:
            funding_df = self.resampler.resample_funding_data(funding_df)
        if not oi_df.empty:
            oi_df = self.resampler.resample_oi_data(oi_df)
        if not liquidation_df.empty:
            liquidation_df = self.resampler.resample_liquidation_data(liquidation_df)
        if not long_short_df.empty:
            long_short_df = self.resampler.resample_long_short_data(long_short_df)
        if not taker_flow_df.empty:
            taker_flow_df = self.resampler.resample_taker_flow_data(taker_flow_df)
        
        # Validate data
        if not funding_df.empty and not self.validator.validate_funding_data(funding_df):
            logger.error("Funding data validation failed", errors=self.validator.get_errors())
            return
        
        if not oi_df.empty and not self.validator.validate_oi_data(oi_df):
            logger.error("OI data validation failed", errors=self.validator.get_errors())
            return
        
        if not liquidation_df.empty and not self.validator.validate_liquidation_data(liquidation_df):
            logger.error("Liquidation data validation failed", errors=self.validator.get_errors())
            return
        
        if not long_short_df.empty and not self.validator.validate_long_short_data(long_short_df):
            logger.error("Long/short data validation failed", errors=self.validator.get_errors())
            return
        
        logger.info("CoinGlass data ingested and validated")
    
    def _ingest_hyperliquid_hourly(self, start_time: datetime, end_time: datetime):
        """Ingest Hyperliquid price data for the given time range."""
        logger.info(f"Ingesting Hyperliquid data from {start_time} to {end_time}")
        
        # Get candle data
        candles = self.hyperliquid_client.get_candles(
            coin="BTC", interval="1h", 
            start_time=int(start_time.timestamp() * 1000),
            end_time=int(end_time.timestamp() * 1000)
        )
        
        # Convert to DataFrame
        price_data = []
        for candle in candles:
            price_data.append(candle.to_dict())
        
        df = pd.DataFrame(price_data)
        
        # Validate data
        if not df.empty and not self.validator.validate_price_data(df):
            logger.error("Price data validation failed", errors=self.validator.get_errors())
            return
        
        logger.info("Hyperliquid price data ingested and validated", rows=len(df))
    
    def backfill_historical_data(self, days: int = 30):
        """Backfill historical data for the specified number of days."""
        logger.info(f"Starting historical data backfill for {days} days")
        
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days)
            
            # Backfill CoinGlass data
            self._ingest_coinglass_hourly(start_time, end_time)
            
            # Backfill Hyperliquid price data
            self._ingest_hyperliquid_hourly(start_time, end_time)
            
            logger.info(f"Historical data backfill completed for {days} days")
            
        except Exception as e:
            logger.error("Error in historical data backfill", error=str(e))
    
    def close(self):
        """Close all clients."""
        self.coinglass_client.close()
        self.hyperliquid_client.close()