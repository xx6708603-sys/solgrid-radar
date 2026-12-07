"""CLI: run grid A/B + DCA + buy&hold per token, score risk, emit results.

Usage:
  python3 src/run_backtest.py            # fixture mode (offline)
  COINGECKO_API_KEY=... python3 src/run_backtest.py --live

Writes data/results.json and web/data.js (embedded copy so the dashboard
works from file:// without fetch). Prints a summary table.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(__file__))
from engine import GridConfig, run_buy_hold, run_dca, run_grid  # noqa: E402
from fixtures import Candle, load_fixtures, write_fixtures  # noqa: E402
from risk import score_token  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
CAPITAL = 10000.0


def load_live() -> dict:
    """Replace fixtures with CoinGecko data. Requires COINGECKO_API_KEY."""
    from coingecko_client import CoinGeckoClient
    from solana_rpc import SolanaRPC

    cg = CoinGeckoClient()
    if not cg.configured:
        raise SystemExit("COINGECKO_API_KEY not set; run without --live for fixtures")
    # Preflight: confirm the key/plan pair works before spending calls.
    # Prints plan metadata only; the key itself is never printed or logged.
    try:
        usage = cg.key_usage()
        plan = (usage.get("data", {}).get("plan") if isinstance(usage, dict) else None) or cg.plan
        print(f"[live] CoinGecko plan: {plan} via {cg.base}")
    except Exception as exc:
        print(f"[live] CoinGecko /key preflight unavailable ({exc}); "
              f"continuing with configured plan '{cg.plan}'", file=sys.stderr)
    rpc = SolanaRPC()
    fixtures = load_fixtures(os.path.join(ROOT, "data", "fixtures.json"))
    markets = {m["id"]: m for m in cg.markets([t.coingecko_id for t in fixtures.values()])}
    out = {}
    for sym, t in fixtures.items():
        chart = cg.market_chart(t.coingecko_id, days=90)
        prices = chart["prices"]
        vols = dict(chart.get("total_volumes", []))
        candles = []
        for i, (ts_ms, price) in enumerate(prices):
            prev = prices[i - 1][1] if i else price
            candles.append(Candle(int(ts_ms // 1000), prev, max(prev, price),
                                  min(prev, price), price, vols.get(ts_ms, 0.0)))
        m = markets.get(t.coingecko_id, {})
        top_pools = cg.token_top_pools(t.mint)
        pools = [x for x in top_pools.get("included", []) if x.get("type") == "pool"]
        liquidity = 0.0
        if pools:
            best = max(pools, key=lambda p: float(p["attributes"].get("reserve_in_usd") or 0))
            liquidity = float(best["attributes"].get("reserve_in_usd") or 0)
            t.pool_address = best["attributes"].get("address", t.pool_address)
            rows = cg.pool_ohlcv(t.pool_address, "hour", 1, 1000)
            # Only prefer onchain OHLCV when it has enough history;
            # otherwise keep the 90d market_chart series.
            if rows and len(rows) >= 100:
                candles = [Candle(int(r[0]), r[1], r[2], r[3], r[4], r[5])
                           for r in sorted(rows)]
                t.data_source = "CoinGecko onchain pool OHLCV (hourly)"
            else:
                t.data_source = "CoinGecko market_chart (90d)"
        if not pools:
            t.data_source = "CoinGecko market_chart (90d)"
        t.name = t.name.replace(" (fixture)", "")
        t.candles = candles
        t.market_cap_usd = float(m.get("market_cap") or t.market_cap_usd)
        t.pool_liquidity_usd = liquidity or t.pool_liquidity_usd
        try:
            t.top10_holder_share = rpc.top10_holder_share(t.mint)
        except Exception as exc:  # keep fixture share, surface the failure
            print(f"[warn] RPC holder share failed for {sym}: {exc}", file=sys.stderr)
        out[sym] = t
    return out


def summarize(res) -> dict:
    d = asdict(res)
    # downsample curve for the dashboard (every 6h)
    d["equity_curve"] = d["equity_curve"][::6]
    d["trade_log"] = d["trade_log"][:200]
    return d


def main() -> None:
    live = "--live" in sys.argv
    fixture_path = os.path.join(ROOT, "data", "fixtures.json")
    if not os.path.exists(fixture_path):
        write_fixtures(fixture_path)
    tokens = load_live() if live else load_fixtures(fixture_path)

    results = {"mode": "live" if live else "fixture (synthetic data)",
               "capital_usd": CAPITAL, "tokens": {}}
    for sym, t in tokens.items():
        runs = [
            run_grid(t.candles, CAPITAL, GridConfig(band_pct=0.40, grids=20, per_grid_usd=150)),
            run_grid(t.candles, CAPITAL, GridConfig(band_pct=0.20, grids=20, per_grid_usd=150)),
            run_dca(t.candles, CAPITAL, daily_usd=50),
            run_buy_hold(t.candles, CAPITAL),
        ]
        risk = score_token(t.candles, t.market_cap_usd, t.pool_liquidity_usd,
                           t.top10_holder_share)
        results["tokens"][sym] = {
            "name": t.name, "mint": t.mint, "pool_address": t.pool_address,
            "data_source": getattr(t, "data_source", "fixture (synthetic)"),
            "risk": risk, "strategies": [summarize(r) for r in runs],
            "price_series": [[c.ts, c.close] for c in t.candles[::6]],
        }
        print(f"\n== {sym}  risk {risk['score']} ({risk['grade']}) ==")
        for r in runs:
            print(f"  {r.strategy:24s} ret {r.total_return_pct:+7.2f}%  "
                  f"maxDD {r.max_drawdown_pct:7.2f}%  trades {r.trades:4d}  "
                  f"realized {r.realized_grid_profit:+8.2f}  fees {r.fees_paid:7.2f}  "
                  f"breaker {r.breaker_events}")

    with open(os.path.join(ROOT, "data", "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f)
    with open(os.path.join(ROOT, "web", "data.js"), "w", encoding="utf-8") as f:
        f.write("window.SOLGRID_DATA = " + json.dumps(results) + ";\n")
    print("\nwrote data/results.json and web/data.js")


if __name__ == "__main__":
    main()
