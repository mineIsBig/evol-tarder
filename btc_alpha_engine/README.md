# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, taker flow
- **Multi-Horizon Modeling**: Models for 1h, 4h, 8h, 12h, 24h prediction horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit, 5% EOD trailing loss limit
- **Paper Trading**: Full paper trading support with realistic execution simulation
- **Shadow Trading**: Safe shadow trading mode for live validation
- **Production Architecture**: Clean architecture with typed Python, tests, and comprehensive logging

## Risk Rules

### Rule 1: Daily Loss Limit (5%)
- Account equity cannot drop more than 5% from the day's opening equity at any point during the day
- Trading day resets at 00:00 UTC
- If breached: flatten positions (if configured), disable new trades, log breach, persist state

### Rule 2: EOD Trailing Loss Limit (5%)
- End-of-day account equity cannot drop more than 5% from the end-of-day high water mark
- EOD high water mark updates only from end-of-day equity, not intraday peaks
- If breached: same actions as Rule 1

## Setup

### 1. Install Dependencies

```bash
# Using Poetry
poetry install

# Or using pip
pip install -r requirements.txt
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
poetry run python scripts/backfill_coinglass.py --days 30
```

### 5. Train Models

```bash
poetry run python scripts/train_walk_forward.py
```

### 6. Run Paper Trading

```bash
poetry run python scripts/paper_trade.py
```

## Live Trading (Advanced)

Live trading is **disabled by default**. To enable:

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API keys
3. Test with shadow trading first:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
4. Monitor logs carefully before enabling live orders

## Architecture

```
src/
├── common/          # Configuration, logging, types
├── data/            # API clients, ingestion, validation
├── storage/         # Database models, session management
├── features/        # Feature engineering pipeline
├── labels/          # Label generation for training
├── models/          # ML models, registry, calibration
├── research/        # Walk-forward validation, evolutionary search
├── portfolio/       # Signal ensemble, consensus, sizing
├── risk/            # Account state, drawdown rules, kill switch
├── execution/       # Order routing, paper broker, Hyperliquid adapter
├── live/            # Inference loop, trade loop, health checks
└── orchestrator/    # Scheduling, research/training/live cycles
```

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/test_risk.py
```

## Configuration

All configuration is managed through:
- Environment variables (`.env` file)
- YAML config files in `config/` directory
- Feature flags for safe operation

See individual config files for detailed parameter documentation.

## API Documentation

### CoinGlass API
- Historical funding OHLC
- Open interest OHLC
- Liquidation history
- Long/short ratios
- Taker buy/sell flow

### Hyperliquid API
- Candle data (REST)
- Account info (authenticated)
- Order placement (authenticated - disabled by default)
- WebSocket streaming (optional)

## Safety Checklist

Before enabling live trading:
- [ ] `LIVE_TRADING_ENABLED=true` in .env
- [ ] Hyperliquid API keys configured
- [ ] Testnet verification complete
- [ ] Shadow trading run for 7+ days
- [ ] Risk limits verified in paper mode
- [ ] Kill switch tested
- [ ] Database backups configured
- [ ] Monitoring and alerting set up

## License

Proprietary - All rights reserved.
