"""CoinGecko API client (Demo and paid plans). Key is read from the
COINGECKO_API_KEY environment variable only; it is never written to code,
files or logs.

Plan handling (official docs): Demo keys use https://api.coingecko.com/api/v3
with header `x-cg-demo-api-key`; paid plans (Analyst, Lite, Pro, Enterprise)
use https://pro-api.coingecko.com/api/v3 with header `x-cg-pro-api-key`.
Set COINGECKO_PLAN=analyst for the hackathon Analyst key (or demo/lite/pro).
A key sent to the wrong host/header is rejected, so the plan must match.

Endpoints used:
- GET /coins/{id}/market_chart            historical price/mcap/volume
- GET /coins/markets                      market cap / volume snapshot
- GET /onchain/search/pools               find pools by token
- GET /onchain/networks/{network}/tokens/{address}   token + top pools
- GET /onchain/networks/{network}/pools/{pool_address}/ohlcv/{timeframe}
- GET /key                                plan/usage preflight (paid plans)

Without a key, callers fall back to local fixtures.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

DEMO_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"
PAID_PLANS = {"analyst", "lite", "pro", "enterprise", "basic", "paid"}


def plan_config(plan: str) -> tuple[str, str]:
    """Return (base_url, auth_header_name) for a plan name."""
    if (plan or "").strip().lower() in PAID_PLANS:
        return PRO_BASE, "x-cg-pro-api-key"
    return DEMO_BASE, "x-cg-demo-api-key"


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, plan: str | None = None):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "")
        self.plan = (plan or os.environ.get("COINGECKO_PLAN", "demo")).strip().lower()
        self.base, self.header = plan_config(self.plan)

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _get(self, path: str, params: dict | None = None) -> dict:
        if not self.configured:
            raise RuntimeError("COINGECKO_API_KEY not set; use fixture fallback")
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={
            self.header: self.api_key, "accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise RuntimeError(
                    f"CoinGecko rejected the key (HTTP {exc.code}) on plan "
                    f"'{self.plan}' via {self.base}. Check COINGECKO_PLAN matches "
                    "the key: hackathon Analyst keys need COINGECKO_PLAN=analyst "
                    "(pro host + x-cg-pro-api-key); Demo keys need demo."
                ) from exc
            raise

    def key_usage(self) -> dict:
        """Plan/usage preflight (paid plans). Returns plan metadata, never the key."""
        return self._get("/key")

    def market_chart(self, coin_id: str, days: int = 90) -> dict:
        """Hourly granularity for 1-90 days; returns prices/market_caps/total_volumes."""
        return self._get(f"/coins/{coin_id}/market_chart",
                         {"vs_currency": "usd", "days": days})

    def markets(self, coin_ids: list) -> list:
        return self._get("/coins/markets", {
            "vs_currency": "usd", "ids": ",".join(coin_ids),
            "price_change_percentage": "24h,7d"})

    def search_pools(self, query: str) -> dict:
        return self._get("/onchain/search/pools", {"query": query})

    def token_top_pools(self, mint: str, network: str = "solana") -> dict:
        return self._get(f"/onchain/networks/{network}/tokens/{mint}",
                         {"include": "top_pools"})

    def pool_ohlcv(self, pool_address: str, timeframe: str = "hour",
                   aggregate: int = 1, limit: int = 1000,
                   network: str = "solana") -> list:
        """Returns ohlcv_list rows: [ts, open, high, low, close, volume]."""
        data = self._get(
            f"/onchain/networks/{network}/pools/{pool_address}/ohlcv/{timeframe}",
            {"aggregate": aggregate, "limit": limit, "currency": "usd",
             "include_empty_intervals": "true"})
        return data.get("data", {}).get("attributes", {}).get("ohlcv_list", [])
