from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, Numeric, Boolean, Text, ForeignKey, Index, JSON, Float
declare_base = None
try:
    from sqlalchemy.orm import declarative_base
    declare_base = declarative_base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base
    declare_base = declarative_base

Base = declare_base()

class Instrument(Base):
    __tablename__ = "instruments"
    
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), unique=True, nullable=False)
    base_currency = Column(String(10), nullable=False)
    quote_currency = Column(String(10), nullable=False)
    exchange = Column(String(50), nullable=False)
    tick_size = Column(Numeric(20, 10), nullable=False)
    lot_size = Column(Numeric(20, 10), nullable=False)
    min_order_size = Column(Numeric(20, 10), nullable=False)
    max_leverage = Column(Numeric(10, 2), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    price_bars = relationship("PriceBar1h", back_populates="instrument")
    funding_data = relationship("CgFunding1h", back_populates="instrument")
    oi_data = relationship("CgOi1h", back_populates="instrument")
    liquidation_data = relationship("CgLiquidations1h", back_populates="instrument")
    long_short_data = relationship("CgLongShort1h", back_populates="instrument")
    taker_flow_data = relationship("CgTakerFlow1h", back_populates="instrument")


class PriceBar1h(Base):
    __tablename__ = "price_bars_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open_price = Column(Numeric(20, 10), nullable=False)
    high_price = Column(Numeric(20, 10), nullable=False)
    low_price = Column(Numeric(20, 10), nullable=False)
    close_price = Column(Numeric(20, 10), nullable=False)
    volume = Column(Numeric(30, 10), nullable=False)
    quote_volume = Column(Numeric(30, 10))
    trades = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="price_bars")
    
    __table_args__ = (
        Index("idx_price_bars_1h_timestamp", "timestamp"),
        Index("idx_price_bars_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )


class CgFunding1h(Base):
    __tablename__ = "cg_funding_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    funding_rate = Column(Numeric(20, 10), nullable=False)
    mark_price = Column(Numeric(20, 10))
    index_price = Column(Numeric(20, 10))
    open_interest = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="funding_data")
    
    __table_args__ = (
        Index("idx_cg_funding_1h_timestamp", "timestamp"),
        Index("idx_cg_funding_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )


class CgOi1h(Base):
    __tablename__ = "cg_oi_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open_interest = Column(Numeric(30, 10), nullable=False)
    volume = Column(Numeric(30, 10))
    price = Column(Numeric(20, 10))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="oi_data")
    
    __table_args__ = (
        Index("idx_cg_oi_1h_timestamp", "timestamp"),
        Index("idx_cg_oi_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )


class CgLiquidations1h(Base):
    __tablename__ = "cg_liquidations_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_liquidations_usd = Column(Numeric(30, 10), default=0)
    short_liquidations_usd = Column(Numeric(30, 10), default=0)
    total_liquidations_usd = Column(Numeric(30, 10), nullable=False)
    long_liquidations_count = Column(Integer, default=0)
    short_liquidations_count = Column(Integer, default=0)
    total_liquidations_count = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="liquidation_data")
    
    __table_args__ = (
        Index("idx_cg_liquidations_1h_timestamp", "timestamp"),
        Index("idx_cg_liquidations_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )


class CgLongShort1h(Base):
    __tablename__ = "cg_long_short_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_short_ratio = Column(Numeric(20, 10), nullable=False)
    long_account_pct = Column(Numeric(10, 4), nullable=False)
    short_account_pct = Column(Numeric(10, 4), nullable=False)
    long_position_pct = Column(Numeric(10, 4), nullable=False)
    short_position_pct = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="long_short_data")
    
    __table_args__ = (
        Index("idx_cg_long_short_1h_timestamp", "timestamp"),
        Index("idx_cg_long_short_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )


class CgTakerFlow1h(Base):
    __tablename__ = "cg_taker_flow_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    buy_volume = Column(Numeric(30, 10), nullable=False)
    sell_volume = Column(Numeric(30, 10), nullable=False)
    buy_sell_ratio = Column(Numeric(20, 10), nullable=False)
    buy_notional = Column(Numeric(30, 10))
    sell_notional = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    instrument = relationship("Instrument", back_populates="taker_flow_data")
    
    __table_args__ = (
        Index("idx_cg_taker_flow_1h_timestamp", "timestamp"),
        Index("idx_cg_taker_flow_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )