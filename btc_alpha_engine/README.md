# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, taker flow
- **Multi-Horizon Modeling**: 1h, 4h, 8h, 12h, 24h prediction horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit, 5% EOD trailing loss limit
- **Paper Trading**: Fully functional without live exchange keys
- **Shadow Trading**: Test live logic without real orders (disabled by default)

## Architecture

```
btc_alpha_engine/
├── src/
│   ├── common/         # Configuration, logging, types
│   ├── data/           # API clients, ingestion, validation
│   ├── storage/        # Database models, session management
│   ├── features/       # Feature engineering pipelines
│   ├── labels/         # Label generation for training
│   ├── models/         # ML models and registry
│   ├── research/       # Walk-forward validation, evolutionary search
│   ├── portfolio/      # Signal ensemble, sizing, constraints
│   ├── risk/           # Account state, drawdown rules, kill switches
│   ├── execution/      # Order routing, paper/live brokers
│   ├── live/           # Inference and trading loops
│   └── orchestrator/   # Scheduling and coordination
├── config/             # YAML configuration files
├── scripts/            # CLI scripts for operations
├── tests/              # Unit and integration tests
└── migrations/         # Alembic database migrations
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
- Trading day resets at 00:00 UTC
- If breached: flatten positions (if configured) and disable new trades

### EOD Trailing Loss Limit (5%)
- End-of-day account equity cannot drop more than 5% from the EOD high water mark
- EOD high water mark updates only at day close, not intraday peaks
- If breached: flatten positions (if configured) and disable new trades

### Kill Switch
- Immediate position flattening via emergency cancel
- Trading halt until operator intervention
- All state persisted to database

## Live Trading

**⚠️ WARNING: Live trading is disabled by default.**

To enable shadow/live mode:

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API credentials
3. Run shadow trading first to verify:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
4. Monitor logs and verify behavior matches paper trading

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/test_risk.py
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_URL` | PostgreSQL connection string | - |
| `DB_URL_FALLBACK` | SQLite fallback for dev | `sqlite:///btc_alpha.db` |
| `COINGLASS_API_KEY` | CoinGlass API key | - |
| `HYPERLIQUID_PRIVATE_KEY` | Hyperliquid private key | - |
| `HYPERLIQUID_PUBLIC_KEY` | Hyperliquid public key | - |
| `LIVE_TRADING_ENABLED` | Enable live trading | `false` |
| `PAPER_MODE` | Use paper broker | `true` |
| `FLATTEN_ON_BREACH` | Flatten on risk breach | `true` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Configuration Files

- `config/assets.yaml` - Trading instrument parameters
- `config/data_sources.yaml` - API endpoints and rate limits
- `config/model_registry.yaml` - Model configurations
- `config/risk_limits.yaml` - Risk parameters
- `config/walk_forward.yaml` - Validation parameters
- `config/live_trading.yaml` - Trading execution settings

## Troubleshooting

### Database Connection Issues
- Verify PostgreSQL is running: `pg_isready`
- Check credentials in `.env`
- Fallback to SQLite for local development

### API Rate Limits
- CoinGlass: 100 requests/minute (configured)
- Hyperliquid: Configured with backoff
- Check logs for rate limit warnings

### Model Training Issues
- Ensure sufficient historical data (minimum 30 days recommended)
- Check feature store has data: `SELECT COUNT(*) FROM feature_store_1h`
- Verify labels are computed: `SELECT COUNT(*) FROM labels_1h`

## License

Proprietary - All rights reserved.

## Manual Setup Checklist

Before running in production:

- [ ] Verify CoinGlass API key is valid and has required endpoints
- [ ] Verify Hyperliquid testnet credentials (for shadow trading)
- [ ] Configure database with appropriate backups
- [ ] Set up monitoring and alerting
- [ ] Test kill switch functionality
- [ ] Verify risk limits match trading mandate
- [ ] Document operator intervention procedures
