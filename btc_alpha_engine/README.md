# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals for multi-horizon alpha generation.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, and taker flow
- **Multi-Horizon Modeling**: Train models across 1h, 4h, 8h, 12h, 24h horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit, 5% EOD trailing loss limit with UTC reset
- **Paper Trading**: Fully functional paper trading without live exchange keys
- **Shadow Trading**: Compare signals against live market without execution
- **Production Architecture**: Clean architecture with typed Python, comprehensive logging, and kill-switch protections

## Architecture

```
btc_alpha_engine/
├── src/
│   ├── common/          # Configuration, logging, types
│   ├── data/            # API clients, ingestion, validation
│   ├── storage/         # Database models and session management
│   ├── features/        # Feature engineering pipelines
│   ├── labels/          # Label generation for training
│   ├── models/          # Model implementations and registry
│   ├── research/        # Walk-forward validation, scoring, selection
│   ├── portfolio/       # Signal ensemble, sizing, constraints
│   ├── risk/            # Account state, drawdown rules, kill switches
│   ├── execution/       # Order routing, paper broker, adapters
│   ├── live/            # Inference and trading loops
│   └── orchestrator/    # Scheduling and lifecycle management
├── config/              # YAML configuration files
├── scripts/             # CLI scripts for operations
├── tests/               # Unit and integration tests
└── migrations/            # Alembic database migrations
```

## Setup

### 1. Install Dependencies

```bash
cd btc_alpha_engine
poetry install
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

## Risk Rules

### Daily Loss Limit (5%)
- Account equity cannot drop more than 5% from the day's opening equity at any point during the day
- Opening equity is captured at 00:00 UTC
- Breach triggers position flattening and trading halt

### EOD Trailing Loss Limit (5%)
- End-of-day account equity cannot drop more than 5% from the end-of-day high water mark
- EOD high water mark updates only from end-of-day equity, not intraday peaks
- Trading day resets at 00:00 UTC

### Breach Handling
- If either rule is breached:
  - Flatten positions if `FLATTEN_ON_BREACH=true`
  - Disable new trades until next UTC reset or operator intervention
  - Log breach reason with full context
  - Persist state to database

## Enabling Live Trading

**WARNING**: Live trading is disabled by default. Only enable after thorough testing.

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API keys in `.env`
3. Run shadow trading first to validate signals:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
4. Monitor for several days before enabling live execution

## Configuration

All configuration is managed through YAML files in `config/`:

- `assets.yaml` - Trading instrument definitions
- `data_sources.yaml` - API endpoints and rate limits
- `model_registry.yaml` - Model configurations
- `risk_limits.yaml` - Risk parameters
- `walk_forward.yaml` - Validation parameters
- `live_trading.yaml` - Trading execution settings

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/test_risk.py
```

## API Documentation

### CoinGlass API
The CoinGlass client implements the following endpoints:
- Funding Rate OHLC: `/futures/fundingRateOhlc`
- Open Interest OHLC: `/futures/openInterestOhlc`
- Liquidation History: `/futures/liquidationHistory`
- Long/Short Ratio: `/futures/longShortRatio`
- Taker Buy/Sell: `/futures/takerBuySellVol`

### Hyperliquid API
The Hyperliquid client implements:
- Market data: `/info` endpoints
- Trading: `/exchange` endpoints (disabled by default)

## Security

- Never commit `.env` files
- Use environment variables for all secrets
- Live trading is feature-flagged OFF by default
- All trading operations require explicit opt-in

## License

MIT License - See LICENSE file for details

## Disclaimer

This software is for educational and research purposes only. Trading cryptocurrencies involves substantial risk of loss. Past performance is not indicative of future results. Always test thoroughly in paper mode before considering live trading.