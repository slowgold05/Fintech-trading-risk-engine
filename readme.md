# Sentinel Markets

Sentinel Markets is a U.S. equities research and paper-trading workspace. Explore the market, practice orders with simulated funds, and review performance and risk against an auditable account ledger.

[Open the live preview](https://fintechapp-preview.gps5zt7wg4yqg.us-east-2.cs.amazonlightsail.com/) · [Features](#features) · [Run locally](#run-locally) · [Deployment and operations](#deployment-and-operations)

> Paper trading uses simulated orders and funds. Research and forecasts are informational and cannot place orders or change risk limits.

## Screenshots

The live Market homepage shows two-year Volatility Terrain for 11 sector ETFs alongside equity breadth, range position, and Market Pulse.

![Sentinel Markets homepage showing Volatility Terrain across 499 trading sessions, equity breadth, range position, and a two-year Market Pulse chart](docs/screenshots/market-overview.png)

| Market news | Learn |
| --- | --- |
| <img src="docs/screenshots/market-news.png" alt="Market news with a publisher-share chart and cached headlines" width="250"> | <img src="docs/screenshots/learn.png" alt="Learn page with a topic index and explanations for charts and portfolio metrics" width="250"> |

## Features

### Public market tools

| Tool | What it does |
| --- | --- |
| Market overview · `/market` | Switch between Terrain and Dial. Track SPY, QQQ, DIA, and IWM, equity breadth, range position, sector ETF moves, the stock heatmap, movers, and market news. Market Pulse sits above news in the Terrain layout and switches between a normalized index comparison and a single-index chart. |
| Volatility Terrain | Inspect daily ranges across sector ETFs with a single-session or five-session mean view and selectable time windows. The surface and range-position meter use split-adjusted daily history. |
| Stock detail · `/market/:symbol` | Review cached quotes, daily candles or line charts, volume, company data, and available events. Signed-in charts support saved preferences, technical indicators such as SMA, EMA, Bollinger Bands, RSI, and MACD, and owned order and execution overlays. |
| Screener and comparison · `/market/screener`, `/market/compare` | Filter the covered universe and compare stored price series. Historical views identify the source and adjustment used and report missing coverage. |
| Sectors and breadth · `/market/sectors`, `/market/breadth` | Compare stock participation, median sector moves, and ETF proxies over compatible closes. Coverage summaries show which securities contributed to the result. |
| News and coverage · `/market/news`, `/market/data-coverage` | Filter cached headlines by symbol, inspect publisher share, and check quote freshness and daily-history coverage. |
| Learn · `/learn` | Read short guides to chart adjustments, the SPY benchmark, cash-flow-adjusted return, position concentration, and order previews. |

### Paper trading and account tools

- **Demo and dashboard.** Start a paper account from **Try the demo** or sign in for a persistent private workspace. When history is available, the demo can seed positions and dated trades. The dashboard summarizes account activity, holdings, and risk.
- **Execution.** Draft market or limit orders from a ticker, watchlist, or the activity page. Preview and confirm are separate steps. Submission rechecks buying power, shares, price bands, concentration, position size, and trading halts. Orders match against opposing paper liquidity in price-time order, with partial fills, cancellations, and a capped simulated counterparty at a usable cached close. The separate direct-trade API requires Alpha Vantage.
- **Activity and organization.** Manage private watchlists, review orders and fills, set close alerts, keep a trade journal, and see account events in the activity inbox. The account workspace includes display and data preferences, CSV transfer, and demo reset. Demo traders can access demo rankings.
- **Portfolio and holdings.** Inspect valuation, cash-flow-adjusted returns, daily and cumulative P&L, drawdown, the SPY price benchmark, allocation, and attribution. Holding details show lots and notes. Portfolio Review brings account performance and exposures together. Missing marks and insufficient history appear as unavailable values.
- **Risk.** Review volatility, beta, historical VaR and expected shortfall, correlations, risk contributions, and stress scenarios. Trade-impact and risk-scenario tools preview hypothetical changes without placing orders.

### Research and simulation

- **Research Desk · `/research`.** Review owned jobs, reports, daily watchlist briefs, cached charts, SEC filings, and company news. Optional Ollama synthesis adds bull, bear, synthesis, and risk notes. The simple synthesis backend receives source summaries and counts rather than full filing text.
- **Simulators · `/research/simulate`.** Explore buy-and-hold and recurring contributions using stored daily prices. Simulations are separate from paper orders and account balances.
- **Forecast Lab · `/forecasts`.** Inspect owned forecast jobs, observed and predicted OHLC, model metadata, and evaluation records. Optional Kronos inference requires extra dependencies and weights. A recorded real inference run verifies execution. Forecast accuracy and revision-safe walk-forward validation remain open.

### Ledger and compliance

Orders and direct trades use idempotency keys. Balanced, hash-chained ledger postings support cash and position reconciliation. Restricted application-role grants and database triggers protect historical postings. [Ledger guide](docs/ledger.md)

The role-gated compliance workspace supports case and evidence review, access governance, MFA, sanctions screening, and operations health. Surveillance and AML rule activation requires independent approval. Sanctions screening can use a local fixture or a configured Yente service. [Security and access](Security.md) · [Control matrix](grc/control_matrix.csv)

## Run locally

Use Docker Desktop, Node.js 22, and npm. From the repository root, create the Compose environment file.

```powershell
Copy-Item .env.compose.example .env.compose
```

Give `POSTGRES_PASSWORD`, `POSTGRES_APP_PASSWORD`, and `JWT_SECRET` independent random values. Use URL-safe random hex for the database passwords and at least 32 random characters for the JWT secret. Start PostgreSQL and FastAPI.

```powershell
docker compose --env-file .env.compose up --build -d
```

In another terminal, start Vite.

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. FastAPI listens on `http://127.0.0.1:8000`, with interactive docs at `/docs` for local development. Compose applies Alembic migrations and grants, and stores local data in dedicated volumes. To stop the stack and retain those volumes, run `docker compose --env-file .env.compose down` from the repository root. [Container setup](docs/container_setup.md) · [PostgreSQL migrations](docs/postgresql_migration.md)

### Data providers and optional models

| Integration | Configuration |
| --- | --- |
| End-of-day prices | Configure `MASSIVE_API_KEY` for Massive grouped-daily quotes. The default keyless scheduler path uses Yahoo Finance for daily history and quotes. Massive history is loaded separately. |
| Company data and news | Set `ALPHA_VANTAGE_API_KEY` for supported company data, provider movers, and the direct-trade price lookup. Set `FINNHUB_API_KEY` for Finnhub news. The keyless news path uses Yahoo Finance RSS. |
| Demo accounts | `DEMO_DAILY_LIMIT` caps new demo signups. Use zero to disable them. Seeding positions and trades needs stored price history. |
| Local research synthesis | The app setting defaults to off. The release Compose configuration enables it and points the API at host Ollama. Install and run Ollama separately with `qwen3:14b` if you want local synthesis. TradingAgents is a separate optional backend. [Research extras](requirements-research.txt) |
| Local forecasts | Kronos is off by default. It needs separate weights, compute, and the [forecast extras](requirements-forecast.txt). |

To load local daily history on demand, use the Yahoo command or the Massive command with a configured key. Raw and split-adjusted bars are separate series. Split-adjusted prices exclude dividends. The `all` chart range uses the stored observations available for that series. [Daily history contract](docs/DAILY_HISTORY_CONTRACT.md)

```powershell
docker compose --env-file .env.compose exec api python -m app.scripts.backfill_yahoo_history --refresh-quotes
docker compose --env-file .env.compose exec api python -m app.scripts.backfill_massive_history --adjustment split_adjusted
```

### Development checks

Run the backend checks from a configured Python environment at the repository root.

```powershell
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Run the frontend checks from `frontend`.

```powershell
npm ci
npm run lint
npm test
npm run build
```

Set `AUDIT_DATABASE_URL` only for a fresh isolated PostgreSQL container. Some tests change roles at cluster scope. Keep environment files, credentials, and database dumps out of Git.

## Deployment and operations

React and TypeScript run behind Nginx, which proxies `/api/` to FastAPI. SQLAlchemy and Alembic manage a private PostgreSQL database. The API process runs scheduled market-data refreshes and operational checks.

The Dec 1, 2026 Lightsail release is **deployment 15** in `us-east-2`. The homepage and database-backed API health check passed after rollout. The scheduler is enabled. AI inference is disabled, and the scheduled research, forecast, and daily-brief limits are zero.

A Dec. 1, 2026 production backfill loaded 499 Massive split-adjusted daily bars per ETF for the 11 sector ETFs and four index ETFs. The stored history runs from Dec. 2, 2024 through Nov. 27, 2026 and feeds Volatility Terrain, Range position, and historical Market Pulse. The scheduled Massive quote refresh does not collect these daily bars. [Live data coverage](https://fintechapp-preview.gps5zt7wg4yqg.us-east-2.cs.amazonlightsail.com/market/data-coverage) · [Hosted release runbook](docs/aws_deployment.md)

## Further reading

- [Product roadmap](Sentinel_Markets_2_0_Roadmap.md) and [implementation history](docs/V2_BACKLOG.md)
- [API inventory](docs/API_INVENTORY.md), [portfolio performance contract](docs/P4A_PERFORMANCE_CONTRACT.md), and [portfolio risk metrics](docs/P4D_PORTFOLIO_RISK_METRICS_CONTRACT.md)
- [Forecast Lab limitations](docs/FORECAST_LAB_OPEN_LIMITATIONS.md) and [forecast cutoff verification](docs/P6F_KRONOS_POINT_IN_TIME_VERIFICATION.md)
- [Architecture diagram](docs/diagrams/sentinel-markets-stack.html) and [diagram notices](docs/diagrams/NOTICE.md)
