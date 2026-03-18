# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- Derivatives data integration (CoinGlass)
- Multi-horizon modeling (1h, 4h, 8h, 12h, 24h)
- Walk-forward validation with purging/embargo
- Risk controls (5% daily loss, 5% EOD trailing loss)
- Paper trading and shadow trading support
- Production-ready architecture

## Setup

1. Install dependencies:
```bash
poetry install
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

3. Initialize database:
```bash
poetry run python scripts/bootstrap_db.py
```

4. Run database migrations:
```bash
poetry run alembic upgrade head
```

5. Backfill historical data:
```bash
poetry run python scripts/backfill_coinglass.py --days 30
```

6. Train models:
```bash
poetry run python scripts/train_walk_forward.py
```

7. Run paper trading:
```bash
poetry run python scripts/paper_trade.py
```

## Risk Rules

- **Daily Loss Limit (5%)**: Account equity cannot drop more than 5% from day"s opening equity
- **EOD Trailing Loss Limit (5%)**: End-of-day equity cannot drop more than 5% from EOD high water mark
- Trading day resets at 00:00 UTC
- Breach triggers position flattening and trading halt

## Live Trading

Live trading is **disabled by default**. To enable:

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API keys
3. Run shadow trading first:
```bash
poetry run python scripts/shadow_live.py
```
4. Monitor for issues before enabling live orders

## Architecture

- **Data**: CoinGlass and Hyperliquid API clients
- **Features**: Price, funding, OI, liquidation, flow features
- **Models**: Logistic regression, LightGBM, Random Forest, regime gating
- **Risk**: Account state, drawdown rules, kill switches
- **Execution**: Paper broker, Hyperliquid adapter
- **Orchestration**: Research, training, live cycles

## Project Structure

```
btc_alpha_engine/
├── config/           # YAML configuration files
├── scripts/          # Utility scripts
├── src/
│   ├── common/       # Shared utilities
│   ├── data/         # Data ingestion
│   ├── storage/      # Database models
│   ├── features/     # Feature engineering
│   ├── labels/       # Label generation
│   ├── models/       # ML models
│   ├── research/     # Research tools
│   ├── portfolio/    # Portfolio management
│   ├── risk/         # Risk management
│   ├── execution/    # Order execution
│   ├── live/         # Live trading
│   └── orchestrator/ # Job scheduling
└── tests/            # Test suite
```

## Configuration

See `config/` directory for all configuration files:
- `assets.yaml` - Trading instrument definitions
- `data_sources.yaml` - API endpoints and settings
- `model_registry.yaml` - Model configurations
- `risk_limits.yaml` - Risk management parameters
- `walk_forward.yaml` - Validation parameters
- `live_trading.yaml` - Trading execution settings
