# BTC Alpha Engine

Adaptive Bitcoin trading engine using CoinGlass derivatives data and price signals.

## Features

- **Derivatives Data Integration**: CoinGlass API for funding rates, open interest, liquidations, long/short ratios, and taker flow
- **Multi-Horizon Modeling**: Models trained for 1h, 4h, 8h, 12h, 24h prediction horizons
- **Walk-Forward Validation**: Strict purging/embargo to prevent data leakage
- **Risk Controls**: 5% daily loss limit and 5% EOD trailing loss limit
- **Paper Trading**: Fully functional paper trading with realistic slippage
- **Shadow Trading**: Optional shadow trading on Hyperliquid testnet
- **Production Architecture**: Clean architecture with typed Python, comprehensive logging, and database persistence

## Architecture

```
btc_alpha_engine/
├── config/           # YAML configuration files
├── scripts/          # Executable scripts
├── src/
│   ├── common/       # Shared utilities, types, config
│   ├── data/         # API clients and data ingestion
│   ├── storage/      # Database models and session management
│   ├── features/     # Feature engineering
│   ├── labels/       # Label generation
│   ├── models/       # ML models and registry
│   ├── research/     # Walk-forward validation and model selection
│   ├── portfolio/    # Signal ensemble and position sizing
│   ├── risk/         # Risk management and kill switches
│   ├── execution/    # Order routing and paper broker
│   ├── live/         # Live trading loops
│   └── orchestrator/ # Job scheduling
└── tests/            # Unit and integration tests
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
- Account equity cannot drop more than 5% from the day's opening equity
- Opening equity is captured at 00:00 UTC each day
- Daily loss floor = opening_equity * 0.95

### EOD Trailing Loss Limit (5%)
- End-of-day account equity cannot drop more than 5% from the EOD high water mark
- EOD high water mark updates only from end-of-day equity, not intraday peaks
- EOD trailing floor = eod_high_water_mark * 0.95

### Breach Handling
- If either rule is breached:
  - Positions are flattened (if `FLATTEN_ON_BREACH=true`)
  - New trades are disabled until next UTC day or operator intervention
  - Breach reason is logged and persisted to database
  - Kill switch is activated

## Live Trading

**Live trading is DISABLED by default.** To enable:

1. Set `LIVE_TRADING_ENABLED=true` in `.env`
2. Configure Hyperliquid API keys
3. Run shadow trading first on testnet:
   ```bash
   poetry run python scripts/shadow_live.py
   ```
4. Monitor for issues before enabling mainnet

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_URL` | PostgreSQL connection string | - |
| `DB_URL_FALLBACK` | SQLite fallback for dev | `sqlite:///btc_alpha.db` |
| `COINGLASS_API_KEY` | CoinGlass API key | - |
| `HYPERLIQUID_PRIVATE_KEY` | Hyperliquid private key | - |
| `HYPERLIQUID_PUBLIC_KEY` | Hyperliquid public key | - |
| `LIVE_TRADING_ENABLED` | Enable live trading | `false` |
| `PAPER_MODE` | Enable paper trading | `true` |
| `FLATTEN_ON_BREACH` | Flatten positions on risk breach | `true` |

### YAML Configs

- `config/assets.yaml` - Trading instrument definitions
- `config/data_sources.yaml` - API endpoints and rate limits
- `config/model_registry.yaml` - Model configurations
- `config/risk_limits.yaml` - Risk parameters
- `config/walk_forward.yaml` - Validation parameters
- `config/live_trading.yaml` - Live trading settings

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src

# Run specific test file
poetry run pytest tests/test_risk.py
```

## Development

```bash
# Format code
poetry run black src tests
poetry run isort src tests

# Type checking
poetry run mypy src
```

## API Documentation

### CoinGlass Client

The `CoinGlassClient` provides access to:
- Funding rate OHLC data
- Open interest OHLC data
- Liquidation history
- Long/short ratios
- Taker buy/sell flow

### Hyperliquid Client

The `HyperliquidClient` provides:
- Market data (candles, order book)
- Account information
- Order placement (when live trading enabled)
- Position tracking

## Database Schema

Key tables:
- `instruments` - Trading pairs
- `price_bars_1h` - Hourly price data
- `cg_funding_1h`, `cg_oi_1h`, `cg_liquidations_1h` - Derivatives data
- `feature_store_1h` - Engineered features
- `labels_1h` - Training labels
- `model_registry` - Trained models
- `signals` - Generated trading signals
- `orders`, `fills`, `positions` - Execution records
- `account_snapshots`, `day_state` - Risk management

## License

MIT License - See LICENSE file for details

## Disclaimer

This software is for educational and research purposes only. Trading cryptocurrencies involves substantial risk of loss. Past performance is not indicative of future results. Always test thoroughly in paper trading mode before considering live trading.