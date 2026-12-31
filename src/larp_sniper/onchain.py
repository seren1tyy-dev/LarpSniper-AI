"""Solana RPC enrichment. Missing, stale or partial data is never considered safe."""

import asyncio
import json
import time
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class HolderSnapshot:
    supply_raw: int
    decimals: int
    creator_pct: float
    top10_pct: float
    fetched_at: float
    slot: int | None


class SolanaHolderEnricher:
    def __init__(self, rpc_url: str, timeout: float = 5.0, max_age_seconds: float = 15.0):
        self.rpc_url = rpc_url
        self.timeout = timeout
        self.max_age_seconds = max_age_seconds
        self._request_id = 0

    def _rpc(self, method: str, params: list) -> dict:
        self._request_id += 1
        body = json.dumps(
            {"jsonrpc": "2.0", "id": self._request_id, "method": method, "params": params}
        ).encode()
        request = urllib.request.Request(
            self.rpc_url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read())
        if "error" in payload or "result" not in payload:
            raise RuntimeError(f"Solana RPC {method} failed")
        return payload["result"]

    async def snapshot(self, mint: str, creator: str) -> HolderSnapshot:
        return await asyncio.to_thread(self._snapshot_sync, mint, creator)

    def _snapshot_sync(self, mint: str, creator: str) -> HolderSnapshot:
        started = time.time()
        supply = self._rpc("getTokenSupply", [mint, {"commitment": "confirmed"}])
        largest = self._rpc("getTokenLargestAccounts", [mint, {"commitment": "confirmed"}])
        creator_accounts = self._rpc(
            "getTokenAccountsByOwner",
            [creator, {"mint": mint}, {"encoding": "jsonParsed", "commitment": "confirmed"}],
        )
        value = supply.get("value") or {}
        amount = int(value.get("amount", "0"))
        decimals = int(value.get("decimals", 0))
        if amount <= 0 or not largest.get("value"):
            raise RuntimeError("holder supply snapshot is incomplete")
        top_amounts = [int(item.get("amount", "0")) for item in largest["value"]]
        creator_amount = 0
        for account in creator_accounts.get("value", []):
            info = account.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
            creator_amount += int(info.get("tokenAmount", {}).get("amount", "0"))
        if time.time() - started > self.max_age_seconds:
            raise RuntimeError("holder snapshot exceeded freshness budget")
        return HolderSnapshot(
            supply_raw=amount,
            decimals=decimals,
            creator_pct=creator_amount / amount * 100,
            top10_pct=sum(top_amounts[:10]) / amount * 100,
            fetched_at=time.time(),
            slot=supply.get("context", {}).get("slot"),
        )
