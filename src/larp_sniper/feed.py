import asyncio
import json
import logging
import random
from collections.abc import AsyncIterator
from typing import Any

from websockets.asyncio.client import connect

log = logging.getLogger(__name__)


class PumpPortalFeed:
    """Reconnectable public launch stream with per-mint trade subscriptions."""

    def __init__(self, url: str, max_backoff: float = 30.0):
        self.url = url
        self.max_backoff = max_backoff

    async def events(self) -> AsyncIterator[dict[str, Any]]:
        delay = 0.5
        subscribed: set[str] = set()
        while True:
            try:
                async with connect(
                    self.url,
                    ping_interval=20,
                    ping_timeout=20,
                    close_timeout=5,
                    max_size=1_048_576,
                    open_timeout=10,
                ) as ws:
                    await ws.send(json.dumps({"method": "subscribeNewToken"}))
                    await ws.send(json.dumps({"method": "subscribeMigration"}))
                    subscribed.clear()
                    delay = 0.5
                    async for raw in ws:
                        try:
                            payload = json.loads(raw)
                            if not isinstance(payload, dict):
                                continue
                            mint = payload.get("mint")
                            is_launch = str(payload.get("txType", "")).lower() == "create" or (
                                "name" in payload and "symbol" in payload
                            )
                            if is_launch and isinstance(mint, str) and mint not in subscribed:
                                await ws.send(
                                    json.dumps({"method": "subscribeTokenTrade", "keys": [mint]})
                                )
                                subscribed.add(mint)
                            yield payload
                        except (ValueError, TypeError):
                            log.debug("Ignoring malformed feed message")
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning("Feed disconnected (%s); retrying in %.1fs", exc, delay)
                await asyncio.sleep(delay + random.uniform(0, delay * 0.15))
                delay = min(delay * 2, self.max_backoff)
