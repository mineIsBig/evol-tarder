# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- **Multi-Source Data Integration**: CoinGlass derivatives data (funding, OI, liquidations, long/short ratios, taker flow) combined with price data from Hyperliquid
- **Multi-Horizon Modeling**: Models trained for 1h, 4h, 8h, 12h, and 24h prediction horizons
- **Walk-Forward Validation**: Strict rolling validation with purging/embargo to prevent data leakage
- **Evolutionary Model Search**: Automated hyperparameter and feature subset optimization
- **Risk Controls**: 5% daily loss limit and 5% EOD trailing loss limit
- **Paper Trading**: Fully functional paper trading environment
- **Shadow Trading**: Live data observation without order submission
- **Production Ready**: Clean architecture, typed Python, comprehensive logging, and kill-switch protections

## Architecture

```
btc_alpha_engine/
├── config/           # YAML configuration files
├── scripts/          # Operational scripts
├── src/
│   ├── common/       # Utilities, types, logging, config
│   ├── data/         # API clients, ingestion, validation
│   ├── storage/      # Database models and session
│   ├── features/     # Feature engineering pipelines
│   ├── labels/       # Label generation for training
│   ├── models/       # ML models and registry
│   ├── research/     # Walk-forward validation, evolutionary search
│   ├── portfolio/    # Signal ensemble, sizing, constraints
│   ├── risk/         # Drawdown rules, kill switches
│   ├── execution/    # Order routing, paper broker
│   ├── live/         # Inference and trade loops
│   └── orchestrator/ # Scheduling and job management
├── tests/            # Unit and integration tests
└── migrations/       # Alembic database migrations
```

## Setup Instructions

### 1. Install Dependencies

```bash
# Using Poetry (recommended)
cd btc_alpha_engine
poetry install

# Or using pip
pip install -e .
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

### 3. Initialize Database

```bash
poetry run python scripts/bootstrap_db.py
```

### 4. Backfill Historical Data

```bash
poetry run python scripts/backfill_coinglass.py --days 90
```

### 5. Train Models

```bash
poetry run python scripts/train_walk_forward.py --horizons 1h,4h,8h,12h,24h
```

### 6. Run Paper Trading

```bash
poetry run python scripts/paper_trade.py
```

## Risk Rule Semantics

The system enforces strict risk rules in both backtesting and live/paper trading:

### Rule 1: Daily Loss Limit (5%)
- **Definition**: Account equity cannot drop more than 5% from the day's opening equity at any point during the day
- **Calculation**: `daily_loss_floor = opening_equity * 0.95`
- **Trigger**: If `current_equity < daily_loss_floor`
- **Action**: 
  - Set `can_trade = False`
  - Log breach reason with timestamp
  - Flatten positions if `FLATTEN_ON_BREACH=true`
  - Persist state to database

### Rule 2: EOD Trailing Loss Limit (5%)
- **Definition**: End-of-day account equity cannot drop more than 5% from the end-of-day high water mark
- **Calculation**: `eod_trailing_floor = eod_high_water_mark * 0.95`
- **Important**: The EOD high water mark updates ONLY from end-of-day equity values, NOT intraday peaks
- **Trigger**: At UTC 00:00, if `closing_equity < eod_trailing_floor`
- **Action**: Same as Rule 1

### UTC Day Reset (00:00)
- Capture opening equity at 00:00 UTC
- Update EOD high water mark from previous day's closing equity
- Reset daily loss floor
- Clear breach flags if conditions allow

## Live Trading Enablement

**⚠️ DANGER: Live trading is DISABLED by default**

To enable live trading after thorough testing:

1. **Set environment variables**:
   ```bash
   LIVE_TRADING_ENABLED=true
   PAPER_MODE=false
   HYPERLIQUID_PRIVATE_KEY=your_key
   HYPERLIQUID_PUBLIC_KEY=your_key
   ```

2. **Verify shadow trading first**:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
   Monitor for 24-48 hours to ensure signals are reasonable.

3. **Enable live trading**:
   ```bash
   poetry run python scripts/paper_trade.py --live
   ```

## Configuration

### Feature Flags (config/live_trading.yaml)

- `live_trading_enabled`: Master switch for live order submission (default: false)
- `paper_mode`: Enable paper trading simulation (default: true)
- `flatten_on_breach`: Close all positions on risk breach (default: true)
- `shadow_mode`: Observe live data without trading (default: false)

### Model Registry (config/model_registry.yaml)

Configure baseline models (logistic regression, LightGBM) and their hyperparameters. Evolutionary search will optimize within these bounds.

### Risk Limits (config/risk_limits.yaml)

Configure position sizing, leverage limits, and volatility adjustment parameters.

## Database Schema

The system uses SQLAlchemy/SQLModel with PostgreSQL (production) or SQLite (development):

- `instruments`: Trading pair metadata
- `price_bars_1h`: Hourly OHLCV data
- `cg_funding_1h`, `cg_oi_1h`, `cg_liquidations_1h`, `cg_long_short_1h`, `cg_taker_flow_1h`: CoinGlass derivatives data
- `feature_store_1h`: Computed features
- `labels_1h`: Training labels for each horizon
- `model_registry`: Trained model metadata
- `walk_forward_runs`: Validation history
- `account_snapshots`, `day_state`: Risk management state
- `signals`, `orders`, `fills`, `positions`: Trading records

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/unit/test_features.py
```

## API Documentation

### CoinGlass Integration

The CoinGlass client implements documented endpoints for:
- Funding rate OHLC: `/futures/fundingRateOhlc` (or equivalent)
- Open interest OHLC: `/futures/openInterestOhlc`
- Liquidation history: `/futures/liquidationHistory`
- Long/short ratio: `/futures/longShortRatio`
- Taker buy/sell: `/futures/takerBuySellVolume`

Note: Exact endpoints depend on CoinGlass API version. The implementation includes rate limiting (100 req/min) and exponential backoff retry.

### Hyperliquid Integration

The Hyperliquid client implements:
- Info API: `/info` for market data
- Exchange API: `/exchange` for order submission (live trading disabled by default)
- WebSocket streaming for real-time data

## Development

```bash
# Format code
poetry run black src tests

# Sort imports
poetry run isort src tests

# Type checking
poetry run mypy src

# Run linting
poetry run flake8 src
```

## License

Proprietary - All rights reserved.

## Checklist for Production Deployment

Before enabling live trading:

- [ ] Configure and verify API keys in environment
- [ ] Run database migrations
- [ ] Backfill at least 90 days of historical data
- [ ] Train models for all horizons
- [ ] Run paper trading for minimum 7 days
- [ ] Verify risk rule enforcement in paper mode
- [ ] Run shadow trading for minimum 48 hours
- [ ] Review model performance metrics
- [ ] Test kill switch functionality
- [ ] Verify database backup procedures
- [ ] Configure monitoring and alerting
- [ ] Review and adjust position sizing parameters
- [ ] Verify exchange wallet has sufficient funds
- [ ] Test emergency position flattening
- [ ] Document operator override procedures

## Support

For issues or questions, contact the quant team.
