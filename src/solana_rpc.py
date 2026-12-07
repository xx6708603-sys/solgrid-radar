"""Read-only Solana JSON-RPC helpers. No signing, no transactions, ever.

Public endpoint default: https://api.mainnet-beta.solana.com (rate-limited;
set SOLANA_RPC_URL to a private provider for heavier use).
Method reference: https://solana.com/docs/rpc/http.md
Methods used: getTokenSupply, getTokenLargestAccounts, getAccountInfo.
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"


class SolanaRPC:
    def __init__(self, url: str | None = None):
        self.url = url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)

    def call(self, method: str, params: list) -> dict:
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                              "params": params}).encode("utf-8")
        req = urllib.request.Request(self.url, data=payload, headers={
            "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if "error" in body:
            raise RuntimeError(f"RPC error in {method}: {body['error']}")
        return body["result"]

    def token_supply(self, mint: str) -> dict:
        return self.call("getTokenSupply", [mint])["value"]

    def top10_holder_share(self, mint: str) -> float:
        supply = float(self.token_supply(mint)["uiAmountString"])
        largest = self.call("getTokenLargestAccounts", [mint])["value"]
        top10 = sum(float(a["uiAmountString"]) for a in largest[:10])
        return top10 / supply if supply else 0.0

    def mint_account(self, mint: str) -> dict:
        return self.call("getAccountInfo", [mint, {"encoding": "jsonParsed"}])["value"]
