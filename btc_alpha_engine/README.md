# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, and taker flow
- **Multi-Horizon Modeling**: Train models across 1h, 4h, 8h, 12h, 24h horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit and 5% EOD trailing loss limit
- **Paper Trading**: Fully functional paper trading with realistic slippage
- **Shadow Trading**: Test live integration without real orders
- **Production Architecture**: Clean architecture with typed Python

## Architecture

```
btc_alpha_engine/
├── src/
│   ├── common/          # Configuration, logging, types
│   ├── data/            # API clients and data ingestion
│   ├── storage/         # Database models and session management
│   ├── features/        # Feature engineering pipelines
│   ├── labels/          # Label generation for training
│   ├── models/          # ML models and registry
│   ├── research/        # Walk-forward validation and backtesting
│   ├── portfolio/       # Signal ensemble and position sizing
│   ├── risk/            # Risk management and kill switches
│   ├── execution/       # Order routing and paper broker
│   ├── live/            # Live trading loops
│   └── orchestrator/    # Job scheduling
├── config/              # YAML configuration files
├── scripts/             # Executable scripts
├── tests/               # Unit and integration tests
└── migrations/          # Alembic database migrations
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

Required environment variables:
- `COINGLASS_API_KEY`: Your CoinGlass API key
- `DB_URL`: PostgreSQL connection string (or use SQLite fallback)
- `HYPERLIQUID_*`: Only needed for live trading (disabled by default)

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
poetry run python scripts/train_walk_forward.py
```

### 6. Run Paper Trading

```bash
poetry run python scripts/paper_trade.py
```

## Risk Rules

### Daily Loss Limit (5%)
- Account equity cannot drop more than 5% from the day's opening equity
- Opening equity is captured at 00:00 UTC
- Breach triggers position flattening and trading halt

### EOD Trailing Loss Limit (5%)
- End-of-day equity cannot drop more than 5% from the EOD high water mark
- EOD high water mark updates only from end-of-day equity (not intraday peaks)
- Trading day resets at 00:00 UTC

### Breach Handling
- If either rule is breached:
  - Positions are flattened (if `FLATTEN_ON_BREACH=true`)
  - New trades are disabled until next UTC reset
  - Breach reason is logged and persisted
  - Operator intervention required to re-enable

## Live Trading

**⚠️ WARNING: Live trading is disabled by default.**

To enable live trading:

1. **Test thoroughly in paper mode first**
2. Set `LIVE_TRADING_ENABLED=true` in `.env`
3. Configure Hyperliquid API keys
4. Run shadow trading to verify integration:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
5. Monitor for several days before enabling live orders

## Configuration

### Feature Flags

- `LIVE_TRADING_ENABLED`: Enable live order submission (default: false)
- `PAPER_MODE`: Run in paper trading mode (default: true)
- `FLATTEN_ON_BREACH`: Close positions on risk breach (default: true)

### Model Configuration

Edit `config/model_registry.yaml` to configure models:

```yaml
models:
  logistic_regression:
    type: "sklearn"
    class: "LogisticRegression"
    params:
      penalty: "elasticnet"
      solver: "saga"
      l1_ratio: 0.5
```

### Risk Limits

Edit `config/risk_limits.yaml`:

```yaml
daily_loss_limit: 0.05        # 5%
eod_trailing_loss_limit: 0.05 # 5%
max_position_size: 0.10       # 10% of equity
max_leverage: 5.0
```

## Testing

Run all tests:
```bash
poetry run pytest
```

Run with coverage:
```bash
poetry run pytest --cov=src
```

## Development

Format code:
```bash
poetry run black src tests
poetry run isort src tests
```

Type checking:
```bash
poetry run mypy src
```

## API Documentation

### CoinGlass Integration

The system uses the CoinGlass API to fetch:
- Funding rate OHLC data
- Open interest OHLC data
- Liquidation history
- Long/short ratios
- Taker buy/sell flow

All data is normalized to hourly UTC timestamps.

### Hyperliquid Integration

The Hyperliquid client supports:
- Market data (candles, ticker)
- Account information
- Order placement and cancellation
- Position tracking
- Paper trading fallback

## Safety Features

1. **Live trading disabled by default** - Must explicitly enable
2. **Environment-based secrets** - No hardcoded API keys
3. **Risk limits enforced** - Both in backtests and live trading
4. **Kill switch** - Emergency position flattening
5. **Idempotency** - Safe to restart without duplicate orders
6. **Comprehensive logging** - Full audit trail

## Troubleshooting

### Database Connection Issues
- Check `DB_URL` in `.env`
- Fallback to SQLite: `DB_URL_FALLBACK=sqlite:///btc_alpha.db`

### API Rate Limits
- CoinGlass: 100 requests/minute (configured in `config/data_sources.yaml`)
- Hyperliquid: Configurable rate limiting with exponential backoff

### Model Training Failures
- Check minimum samples requirement (default: 500)
- Verify data quality in database
- Review walk-forward configuration

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please open a GitHub issue.

## Disclaimer

This software is for educational and research purposes only. Trading cryptocurrencies involves substantial risk of loss. Past performance is not indicative of future results. Always test thoroughly in paper trading mode before using real funds.