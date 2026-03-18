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

### Daily Loss Limit (5%)
Account equity cannot drop more than 5% from the day's opening equity at any point during the day.

### EOD Trailing Loss Limit (5%)
End-of-day account equity cannot drop more than 5% from the end-of-day high water mark.

### Trading Day Reset
Trading day resets at 00:00 UTC.

### Breach Behavior
If either rule is breached:
- Positions are flattened (if configured)
- New trades are disabled until next allowed reset or operator intervention
- The breach reason is logged
- State is persisted

## Live Trading

**WARNING**: Live trading is disabled by default. To enable:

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

Configuration files are in `config/`:
- `assets.yaml`: Trading instrument definitions
- `data_sources.yaml`: API endpoints and rate limits
- `model_registry.yaml`: Model configurations
- `risk_limits.yaml`: Risk management parameters
- `walk_forward.yaml`: Walk-forward validation settings
- `live_trading.yaml`: Live trading parameters

## Testing

Run tests:
```bash
poetry run pytest
```

## Manual Setup Checklist

Before running live trading, ensure:
- [ ] CoinGlass API key is configured
- [ ] Hyperliquid API keys are configured (for live trading)
- [ ] Database is initialized
- [ ] Historical data is backfilled
- [ ] Models are trained
- [ ] Risk limits are reviewed
- [ ] `LIVE_TRADING_ENABLED` is explicitly set to `true`
- [ ] `PAPER_MODE` is set to `false` (for live trading)