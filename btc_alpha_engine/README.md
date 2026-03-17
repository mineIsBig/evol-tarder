# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- Multi-horizon modeling (1h, 4h, 8h, 12h, 24h)
- Derivatives data integration (funding, OI, liquidations, long/short ratios)
- Walk-forward validation with purging/embargo
- Risk controls (5% daily loss, 5% EOD trailing loss)
- Paper trading and shadow trading support
- Production-ready architecture with type hints

## Risk Rules

**Rule 1: Daily Loss Limit (5%)**
- Account equity cannot drop more than 5% from day's opening equity
- Opening equity captured at 00:00 UTC
- Daily loss floor = opening_equity * 0.95

**Rule 2: EOD Trailing Loss Limit (5%)**
- End-of-day equity cannot drop more than 5% from EOD high water mark
- EOD high water mark updates only from end-of-day equity
- EOD trailing floor = eod_high_water_mark * 0.95

On breach:
- Flatten positions if configured
- Disable new trades until next UTC reset
- Log breach reason and persist state

## Setup

1. Install dependencies:
```bash
poetry install
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API keys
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

## Architecture

```
btc_alpha_engine/
├── config/              # YAML configurations
├── src/
│   ├── common/          # Utilities, types, config loading
│   ├── data/            # API clients, ingestion jobs
│   ├── storage/         # Database models
│   ├── features/        # Feature engineering
│   ├── labels/          # Label generation
│   ├── models/          # ML models and registry
│   ├── research/        # Walk-forward, scoring, search
│   ├── portfolio/       # Signal ensemble, sizing, stops
│   ├── risk/            # Risk management, drawdown rules
│   ├── execution/       # Order routing, paper broker
│   ├── live/            # Inference and trade loops
│   └── orchestrator/    # Scheduling and coordination
├── scripts/             # CLI entry points
├── tests/               # Unit and integration tests
└── migrations/          # Alembic migrations
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_URL` | PostgreSQL connection string | Required |
| `COINGLASS_API_KEY` | CoinGlass API key | Required for data |
| `LIVE_TRADING_ENABLED` | Enable live trading | false |
| `PAPER_MODE` | Use paper trading | true |
| `FLATTEN_ON_BREACH` | Flatten on risk breach | true |

## Live Trading (DISABLED BY DEFAULT)

To enable live trading:

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API keys
3. Run shadow trading first:
```bash
poetry run python scripts/shadow_live.py
```
4. Monitor logs and telemetry
5. Enable live mode after validation

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src --cov-report=html
```

## License

MIT License - See LICENSE file
