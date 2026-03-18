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

Live trading is disabled by default. To enable:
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

## Configuration

All configuration is managed through YAML files in `config/`:
- `assets.yaml`: Trading instrument definitions
- `data_sources.yaml`: API endpoints and rate limits
- `model_registry.yaml`: Model configurations
- `risk_limits.yaml`: Risk management parameters
- `walk_forward.yaml`: Validation parameters
- `live_trading.yaml`: Trading execution settings

## Testing

Run tests:
```bash
poetry run pytest
```

Run with coverage:
```bash
poetry run pytest --cov=src
```

## Manual Setup Checklist

Before running live trading, ensure:
- [ ] CoinGlass API key is configured
- [ ] Hyperliquid API keys are configured (for live trading)
- [ ] Database is initialized
- [ ] Historical data is backfilled
- [ ] Models are trained and validated
- [ ] Risk limits are configured appropriately
- [ ] Paper trading has been tested
- [ ] Shadow trading has been tested (if enabling live)

## License

MIT License - See LICENSE file for details