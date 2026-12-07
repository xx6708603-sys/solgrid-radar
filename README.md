# SolGrid Radar — Solana Grid Backtest & Risk Radar

A paper-trading lab for Solana tokens. Pick a token, read its risk radar, then
compare four disciplined strategies on the same price history: a wide grid
(±40%), an active grid (±20%), daily DCA, and buy & hold — all with fees and a
−20% equity circuit breaker. Built for the Superteam Earn **Long Tail: Trading
& Financial Markets** hackathon (CoinGecko data). This project was created
during the hackathon window; strategy ideas were informed by the author's
prior BTC grid/DCA simulation research, but all code here is new.

> Paper trading only. No orders are placed, no wallet is connected, and
> nothing here is investment advice. Backtests do not predict future returns.

## What it does

- **Grid backtest (A/B bands).** Starts from cash, buys one lot when price
  crosses down through a grid level, sells it one level up. 20 grids,
  configurable band (±40% / ±20%), per-grid size and fee (default 0.25%/side,
  a typical DEX swap fee). Reports return, max drawdown, trade count,
  realized grid profit and fees paid.
- **Daily DCA** and **buy & hold** baselines on the identical series, so the
  grid has to earn its complexity.
- **Circuit breaker.** If total equity falls below 80% of starting capital,
  new buys pause (sells continue) until equity recovers to 85% — hysteresis
  so equity hovering at the line cannot toggle buys on and off. The same
  −20% rule the author runs on a live BTC simulation portfolio.
- **Risk radar (0–100, higher = riskier).** Five explainable factors:
  volatility (30), pool liquidity (25), market cap (15), window drawdown (15),
  top-10 holder concentration (15). Each factor shows its subscore and a plain
  -language warning when it dominates.

## How CoinGecko API is used

CoinGecko is the product's data core. The API key is read from the
`COINGECKO_API_KEY` environment variable only (never committed), and
`COINGECKO_PLAN` selects the matching host/header pair: Demo keys use
`https://api.coingecko.com/api/v3` + `x-cg-demo-api-key`; paid plans
(Analyst/Lite/Pro — the hackathon key is Analyst) use
`https://pro-api.coingecko.com/api/v3` + `x-cg-pro-api-key`. A `/key`
preflight verifies the key/plan pair before any data calls.

- `GET /coins/{id}/market_chart` — 90 days of hourly price history (backtest input)
- `GET /coins/markets` — market cap / volume snapshot (risk factor)
- `GET /onchain/networks/solana/tokens/{mint}?include=top_pools` — most liquid pool
- `GET /onchain/networks/solana/pools/{pool_address}/ohlcv/hour` — pool OHLCV
  used for backtests and the liquidity factor

All market data shown in the dashboard is attributed to CoinGecko in the UI.
Without an API key the project runs on deterministic **synthetic fixtures**
(clearly labeled in the UI) so the full pipeline works offline; `--live`
swaps in real CoinGecko data.

## How Solana is used

Solana integration is read-only JSON-RPC against a public endpoint by
default (`SOLANA_RPC_URL` can point elsewhere):

- `getTokenSupply` + `getTokenLargestAccounts` — top-10 holder share
  (the concentration factor of the risk radar)
- `getAccountInfo` — mint account sanity check

Pool discovery goes through CoinGecko's onchain endpoints for the Solana
network. No wallet connection, no signing, no transactions — ever. Paper
trading only.

## Run it

```bash
python3 src/run_backtest.py            # offline, synthetic fixtures
python3 tests/test_engine.py           # self-tests (8 checks)

export COINGECKO_API_KEY=your_key      # never commit this
export COINGECKO_PLAN=analyst          # hackathon key; use demo for Demo keys
python3 src/run_backtest.py --live     # real CoinGecko + Solana RPC data
```

Then open `web/index.html` in a browser (works from `file://`, no server or
CDN needed). Results are also written to `data/results.json`.

## Screenshots

<!-- TODO before submission: dashboard overview, risk radar close-up, breaker moment -->
![Strategy returns](docs/strategy-returns.png)
![Risk scores](docs/risk-scores.png)
![Equity curves](docs/equity-curves.png)

## Findings so far (fixture data — will be replaced with live runs)

- Completed grid round-trips realize positive profit even in crashes, but
  unrealized losses on unsold inventory decide the total result. A grid is
  "buy in steps, sell in steps", not "profit from falling prices".
- Wider bands (±40%) draw down less than active bands (±20%) in downtrends:
  capital deploys slower and fees are lower.
- DCA frequency barely matters; entry cost and final price do. The breaker's
  value is forcing a pause instead of averaging into a collapse.

## Limitations

- Fill model: touching a grid level fills the lot. No slippage, no partial
  fills, no MEV — live DEX results will be worse, especially in thin pools
  (the risk radar penalizes those).
- Public Solana RPC is rate-limited; set `SOLANA_RPC_URL` for heavier use.
- CoinGecko rate limits: Demo ~30 calls/min; Analyst 500 calls/min and
  500K monthly credits. Onchain OHLCV history is capped at 6 months per call.

## Layout

```
src/engine.py           grid / DCA / buy&hold backtests + circuit breaker
src/risk.py             risk radar scoring
src/coingecko_client.py CoinGecko API (env-key only)
src/solana_rpc.py       read-only Solana JSON-RPC
src/fixtures.py         deterministic synthetic data for offline runs
src/run_backtest.py     CLI: writes data/results.json + web/data.js
web/                    zero-dependency static dashboard
tests/                  self-tests
```
