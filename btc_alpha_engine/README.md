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
cd btc_alpha_engine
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

4. Backfill historical data:
```bash
poetry run python scripts/backfill_coinglass.py
```

5. Train models:
```bash
poetry run python scripts/train_walk_forward.py
```

6. Run paper trading:
```bash
poetry run python scripts/paper_trade.py
```

## Risk Rules

- **Daily Loss Limit (5%)**: Account equity cannot drop more than 5% from day's opening equity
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

## Architecture

- **Data**: CoinGlass and Hyperliquid API clients
- **Features**: Price, funding, OI, liquidation, flow features
- **Models**: Logistic regression, LightGBM, regime gating
- **Risk**: Account state, drawdown rules, kill switches
- **Execution**: Paper broker, Hyperliquid adapter
- **Orchestration**: Research, training, live cycles

## Project Structure

```
btc_alpha_engine/
├── config/              # YAML configuration files
├── scripts/             # Executable scripts
├── src/                 # Source code
│   ├── common/          # Shared utilities
│   ├── data/            # Data ingestion
│   ├── storage/         # Database models
│   ├── features/        # Feature engineering
│   ├── labels/          # Label generation
│   ├── models/          # ML models
│   ├── research/        # Research tools
│   ├── portfolio/       # Portfolio management
│   ├── risk/            # Risk management
│   ├── execution/       # Order execution
│   ├── live/            # Live trading loops
│   └── orchestrator/    # Job orchestration
├── tests/               # Test suite
└── migrations/          # Database migrations
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_URL` | PostgreSQL connection string | - |
| `DB_URL_FALLBACK` | SQLite fallback | `sqlite:///btc_alpha.db` |
| `COINGLASS_API_KEY` | CoinGlass API key | - |
| `HYPERLIQUID_PRIVATE_KEY` | Hyperliquid private key | - |
| `HYPERLIQUID_PUBLIC_KEY` | Hyperliquid public key | - |
| `LIVE_TRADING_ENABLED` | Enable live trading | `false` |
| `PAPER_MODE` | Enable paper trading | `true` |
| `FLATTEN_ON_BREACH` | Flatten positions on risk breach | `true` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/test_features.py
```

## License

MIT License - See LICENSE file for details.