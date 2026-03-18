# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals. This system generates long/short signals across multiple time horizons (1h, 4h, 8h, 12h, 24h) using machine learning models trained with strict walk-forward validation.

## ⚠️ Safety First

**LIVE TRADING IS DISABLED BY DEFAULT.** This system is designed for paper trading first, with a clear path to live trading only after thorough validation.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, and taker flow
- **Multi-Horizon Modeling**: Separate models for 1h, 4h, 8h, 12h, and 24h prediction horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit and 5% EOD trailing loss limit with automatic kill switches
- **Paper Trading**: Fully functional paper trading mode with realistic slippage and costs
- **Shadow Trading**: Track live market performance without executing orders
- **Evolutionary Model Search**: Automated hyperparameter and feature subset optimization
- **Consensus Gating**: Multi-horizon signal aggregation with Sharpe-based weighting

## Architecture

```
btc_alpha_engine/
├── config/           # YAML configuration files
├── scripts/          # Executable scripts
├── src/
│   ├── common/       # Shared utilities, types, logging
│   ├── data/         # API clients and data ingestion
│   ├── storage/      # Database models and session management
│   ├── features/     # Feature engineering pipelines
│   ├── labels/       # Label generation for training
│   ├── models/       # ML models and registry
│   ├── research/     # Walk-forward validation and backtesting
│   ├── portfolio/    # Signal ensemble and position sizing
│   ├── risk/         # Risk management and kill switches
│   ├── execution/    # Order routing and paper broker
│   ├── live/         # Live trading loops
│   └── orchestrator/ # Job scheduling and coordination
└── tests/            # Unit and integration tests
```

## Quick Start

### 1. Install Dependencies

```bash
# Install Poetry if not already installed
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
cd btc_alpha_engine
poetry install
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your settings
# Required: COINGLASS_API_KEY
# Optional: HYPERLIQUID keys (only if enabling live trading)
nano .env
```

### 3. Initialize Database

```bash
# Bootstrap database with schema
poetry run python scripts/bootstrap_db.py
```

### 4. Backfill Historical Data

```bash
# Download historical data from CoinGlass
poetry run python scripts/backfill_coinglass.py --days 90
```

### 5. Train Models

```bash
# Run walk-forward validation and train models
poetry run python scripts/train_walk_forward.py
```

### 6. Run Paper Trading

```bash
# Start paper trading (default mode)
poetry run python scripts/paper_trade.py
```

## Risk Rules

### Daily Loss Limit (5%)
- Account equity cannot drop more than 5% from the day's opening equity
- Opening equity is captured at 00:00 UTC
- If breached: positions flattened, trading disabled until next day

### EOD Trailing Loss Limit (5%)
- End-of-day account equity cannot drop more than 5% from the EOD high water mark
- EOD high water mark updates only from end-of-day equity (not intraday peaks)
- Trading day resets at 00:00 UTC
- If breached: positions flattened, trading disabled

### Kill Switch Behavior
When either rule is breached:
1. Flatten all positions (if `FLATTEN_ON_BREACH=true`)
2. Set `can_trade=false` in account state
3. Log breach reason with timestamp
4. Persist state to database
5. Disable new trades until next UTC day or operator intervention

## Enabling Live Trading

**WARNING: Only proceed after extensive paper trading validation.**

1. **Set up Hyperliquid account:**
   - Create account at https://hyperliquid.xyz
   - Fund testnet wallet for initial testing
   - Generate API keys

2. **Configure environment:**
   ```bash
   # Edit .env
   LIVE_TRADING_ENABLED=true
   PAPER_MODE=false
   HYPERLIQUID_PRIVATE_KEY=your_key
   HYPERLIQUID_PUBLIC_KEY=your_key
   ```

3. **Run shadow trading first:**
   ```bash
   # Track live signals without executing
   poetry run python scripts/shadow_live.py
   ```

4. **Enable live trading:**
   ```bash
   # After shadow trading validation
   poetry run python scripts/paper_trade.py --live
   ```

## Configuration Files

### config/assets.yaml
Trading instrument configuration (BTC/USD parameters)

### config/data_sources.yaml
API endpoints, rate limits, and retry settings

### config/model_registry.yaml
Model types and default hyperparameters

### config/risk_limits.yaml
Risk thresholds and position sizing rules

### config/walk_forward.yaml
Walk-forward validation parameters

### config/live_trading.yaml
Live trading schedule and intervals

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

### CoinGlass Endpoints
- Funding Rate OHLC: Historical funding rates
- Open Interest OHLC: OI changes over time
- Liquidation History: Forced liquidation events
- Long/Short Ratio: Position sentiment
- Taker Buy/Sell: Flow analysis

### Hyperliquid Endpoints
- Market Data: Candle snapshots and trades
- Account Info: Position and balance queries
- Order Management: Place/cancel orders (live trading only)

## Troubleshooting

### Database Connection Issues
```bash
# Test database connection
poetry run python -c "from src.storage.session import test_connection; test_connection()"
```

### API Rate Limits
- CoinGlass: 100 requests/minute (configurable)
- Hyperliquid: 1200 requests/minute

### Memory Issues with Large Datasets
```bash
# Use Polars backend for large datasets
export DATA_BACKEND=polars
```

## Development

```bash
# Format code
poetry run black src tests
poetry run isort src tests

# Type checking
poetry run mypy src

# Run linting
poetry run flake8 src
```

## License

MIT License - See LICENSE file for details

## Disclaimer

This software is for educational and research purposes only. Cryptocurrency trading carries substantial risk of loss. Past performance does not guarantee future results. The authors assume no liability for trading losses incurred from using this software.

## Support

For issues and feature requests, please open a GitHub issue.

## Manual Setup Checklist

Before running in production, verify:

- [ ] CoinGlass API key obtained and configured
- [ ] Database connection tested
- [ ] Historical data backfilled (minimum 30 days recommended)
- [ ] Models trained and validated
- [ ] Paper trading run for at least 1 week
- [ ] Risk limits configured appropriately
- [ ] Kill switch tested manually
- [ ] Hyperliquid testnet account funded (if enabling live trading)
- [ ] Shadow trading validated (if enabling live trading)
- [ ] `LIVE_TRADING_ENABLED=false` in production until ready
