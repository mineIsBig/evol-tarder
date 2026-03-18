# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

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

## Architecture

See individual module documentation for details.
