import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd

from src.data.coinglass_client import CoinGlassClient
from src.storage.database import get_session_maker
from src.storage.models import (
    PriceBar, CGFunding, CGOpenInterest, CGLiquidations, 
    CGLongShortRatio, CGTakerFlow
)
from src.data.validators import validate_data_quality

logger = logging.getLogger(__name__)


class DataIngestionJob:
    def __init__(self):
        self.coinglass_client = CoinGlassClient()
        self.session_maker = get_session_maker()
        
    async def close(self):
        """Close all connections."""
        await self.coinglass_client.close()
        
    async def backfill_historical_data(self, symbol: str = "BTC", 
                                     start_date: Optional[datetime] = None,
                                     end_date: Optional[datetime] = None,
                                     batch_size: int = 1000) -> bool:
        """Backfill historical data for a symbol."""
        logger.info(f"Starting backfill for {symbol} from {start_date} to {end_date}")
        
        try:
            # Get data from CoinGlass
            funding_data = await self.coinglass_client.get_funding_ohlc(symbol, "1h", batch_size)
            oi_data = await self.coinglass_client.get_oi_ohlc(symbol, "1h", batch_size)
            liquidation_data = await self.coinglass_client.get_liquidation_history(symbol, "1h", batch_size)
            long_short_data = await self.coinglass_client.get_long_short_ratio(symbol, "1h", batch_size)
            taker_flow_data = await self.coinglass_client.get_taker_buy_sell(symbol, "1h", batch_size)
            
            # Validate data quality
            if not validate_data_quality(funding_data, "funding"):
                logger.warning("Funding data quality check failed")
            
            # Store in database
            await self._store_funding_data(funding_data, symbol)
            await self._store_oi_data(oi_data, symbol)
            await self._store_liquidation_data(liquidation_data, symbol)
            await self._store_long_short_data(long_short_data, symbol)
            await self._store_taker_flow_data(taker_flow_data, symbol)
            
            logger.info(f"Successfully backfilled data for {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Error during backfill for {symbol}: {e}")
            return False
            
    async def incremental_refresh(self, symbol: str = "BTC", 
                                hours_back: int = 24) -> bool:
        """Refresh recent data incrementally."""
        logger.info(f"Starting incremental refresh for {symbol}, last {hours_back} hours")
        
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours_back)
            
            # Get recent data
            limit = hours_back + 10  # Add buffer
            
            funding_data = await self.coinglass_client.get_funding_ohlc(symbol, "1h", limit)
            oi_data = await self.coinglass_client.get_oi_ohlc(symbol, "1h", limit)
            liquidation_data = await self.coinglass_client.get_liquidation_history(symbol, "1h", limit)
            long_short_data = await self.coinglass_client.get_long_short_ratio(symbol, "1h", limit)
            taker_flow_data = await self.coinglass_client.get_taker_buy_sell(symbol, "1h", limit)
            
            # Filter to time range
            funding_data = self._filter_data_by_time(funding_data, start_time, end_time)
            oi_data = self._filter_data_by_time(oi_data, start_time, end_time)
            liquidation_data = self._filter_data_by_time(liquidation_data, start_time, end_time)
            long_short_data = self._filter_data_by_time(long_short_data, start_time, end_time)
            taker_flow_data = self._filter_data_by_time(taker_flow_data, start_time, end_time)
            
            # Store updated data
            await self._store_funding_data(funding_data, symbol)
            await self._store_oi_data(oi_data, symbol)
            await self._store_liquidation_data(liquidation_data, symbol)
            await self._store_long_short_data(long_short_data, symbol)
            await self._store_taker_flow_data(taker_flow_data, symbol)
            
            logger.info(f"Successfully refreshed data for {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Error during incremental refresh for {symbol}: {e}")
            return False
            
    def _filter_data_by_time(self, data: List[dict], start_time: datetime, 
                           end_time: datetime) -> List[dict]:
        """Filter data to specified time range."""
        if not data:
            return []
            
        filtered_data = []
        for item in data:
            # Assuming timestamp is in milliseconds
            timestamp_ms = item.get("timestamp", 0)
            if isinstance(timestamp_ms, str):
                timestamp_ms = int(timestamp_ms)
            item_time = datetime.fromtimestamp(timestamp_ms / 1000)
            
            if start_time <= item_time <= end_time:
                filtered_data.append(item)
                
        return filtered_data
        
    async def _store_funding_data(self, data: List[dict], symbol: str):
        """Store funding rate data in database."""
        if not data:
            return
            
        session = self.session_maker()
        try:
            for item in data:
                timestamp = datetime.fromtimestamp(int(item["timestamp"]) / 1000)
                
                # Check if record already exists
                existing = session.query(CGFunding).filter(
                    CGFunding.timestamp == timestamp,
                    CGFunding.symbol == symbol
                ).first()
                
                if existing:
                    # Update existing record
                    existing.rate = item.get("rate", 0.0)
                    existing.predicted_rate = item.get("predictedRate")
                else:
                    # Create new record
                    record = CGFunding(
                        timestamp=timestamp,
                        symbol=symbol,
                        rate=item.get("rate", 0.0),
                        predicted_rate=item.get("predictedRate")
                    )
                    session.add(record)
                    
            session.commit()
            logger.info(f"Stored {len(data)} funding records for {symbol}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing funding data: {e}")
            raise
        finally:
            session.close()
            
    async def _store_oi_data(self, data: List[dict], symbol: str):
        """Store open interest data in database."""
        if not data:
            return
            
        session = self.session_maker()
        try:
            for item in data:
                timestamp = datetime.fromtimestamp(int(item["timestamp"]) / 1000)
                
                existing = session.query(CGOpenInterest).filter(
                    CGOpenInterest.timestamp == timestamp,
                    CGOpenInterest.symbol == symbol
                ).first()
                
                if existing:
                    existing.open_interest = item.get("openInterest", 0.0)
                    existing.long_accounts = item.get("longAccounts")
                    existing.short_accounts = item.get("shortAccounts")
                    existing.long_liquidations = item.get("longLiquidations")
                    existing.short_liquidations = item.get("shortLiquidations")
                else:
                    record = CGOpenInterest(
                        timestamp=timestamp,
                        symbol=symbol,
                        open_interest=item.get("openInterest", 0.0),
                        long_accounts=item.get("longAccounts"),
                        short_accounts=item.get("shortAccounts"),
                        long_liquidations=item.get("longLiquidations"),
                        short_liquidations=item.get("shortLiquidations")
                    )
                    session.add(record)
                    
            session.commit()
            logger.info(f"Stored {len(data)} OI records for {symbol}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing OI data: {e}")
            raise
        finally:
            session.close()
            
    async def _store_liquidation_data(self, data: List[dict], symbol: str):
        """Store liquidation data in database."""
        if not data:
            return
            
        session = self.session_maker()
        try:
            for item in data:
                timestamp = datetime.fromtimestamp(int(item["timestamp"]) / 1000)
                
                existing = session.query(CGLiquidations).filter(
                    CGLiquidations.timestamp == timestamp,
                    CGLiquidations.symbol == symbol
                ).first()
                
                if existing:
                    existing.long_liquidations = item.get("longLiquidations", 0.0)
                    existing.short_liquidations = item.get("shortLiquidations", 0.0)
                    existing.long_liquidation_size = item.get("longLiquidationSize", 0.0)
                    existing.short_liquidation_size = item.get("shortLiquidationSize", 0.0)
                else:
                    record = CGLiquidations(
                        timestamp=timestamp,
                        symbol=symbol,
                        long_liquidations=item.get("longLiquidations", 0.0),
                        short_liquidations=item.get("shortLiquidations", 0.0),
                        long_liquidation_size=item.get("longLiquidationSize", 0.0),
                        short_liquidation_size=item.get("shortLiquidationSize", 0.0)
                    )
                    session.add(record)
                    
            session.commit()
            logger.info(f"Stored {len(data)} liquidation records for {symbol}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing liquidation data: {e}")
            raise
        finally:
            session.close()
            
    async def _store_long_short_data(self, data: List[dict], symbol: str):
        """Store long/short ratio data in database."""
        if not data:
            return
            
        session = self.session_maker()
        try:
            for item in data:
                timestamp = datetime.fromtimestamp(int(item["timestamp"]) / 1000)
                
                existing = session.query(CGLongShortRatio).filter(
                    CGLongShortRatio.timestamp == timestamp,
                    CGLongShortRatio.symbol == symbol
                ).first()
                
                if existing:
                    existing.long_ratio = item.get("longRatio", 0.0)
                    existing.short_ratio = item.get("shortRatio", 0.0)
                    existing.long_accounts = item.get("longAccounts", 0)
                    existing.short_accounts = item.get("shortAccounts", 0)
                else:
                    record = CGLongShortRatio(
                        timestamp=timestamp,
                        symbol=symbol,
                        long_ratio=item.get("longRatio", 0.0),
                        short_ratio=item.get("shortRatio", 0.0),
                        long_accounts=item.get("longAccounts", 0),
                        short_accounts=item.get("shortAccounts", 0)
                    )
                    session.add(record)
                    
            session.commit()
            logger.info(f"Stored {len(data)} long/short records for {symbol}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing long/short data: {e}")
            raise
        finally:
            session.close()
            
    async def _store_taker_flow_data(self, data: List[dict], symbol: str):
        """Store taker flow data in database."""
        if not data:
            return
            
        session = self.session_maker()
        try:
            for item in data:
                timestamp = datetime.fromtimestamp(int(item["timestamp"]) / 1000)
                
                existing = session.query(CGTakerFlow).filter(
                    CGTakerFlow.timestamp == timestamp,
                    CGTakerFlow.symbol == symbol
                ).first()
                
                if existing:
                    existing.buy_volume = item.get("buyVolume", 0.0)
                    existing.sell_volume = item.get("sellVolume", 0.0)
                    existing.buy_ratio = item.get("buyRatio", 0.0)
                    existing.sell_ratio = item.get("sellRatio", 0.0)
                else:
                    record = CGTakerFlow(
                        timestamp=timestamp,
                        symbol=symbol,
                        buy_volume=item.get("buyVolume", 0.0),
                        sell_volume=item.get("sellVolume", 0.0),
                        buy_ratio=item.get("buyRatio", 0.0),
                        sell_ratio=item.get("sellRatio", 0.0)
                    )
                    session.add(record)
                    
            session.commit()
            logger.info(f"Stored {len(data)} taker flow records for {symbol}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error storing taker flow data: {e}")
            raise
        finally:
            session.close()
