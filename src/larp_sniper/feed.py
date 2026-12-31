import asyncio
import json
import logging
import random
from collections.abc import AsyncIterator

from websockets.asyncio.client import connect

from .models import TokenLaunch

log = logging.getLogger(__name__)


class PumpPortalFeed:
    """Reconnectable public new-token stream; parsing is intentionally defensive."""

    def __init__(self, url: str, max_backoff: float = 30.0):
        self.url = url
        self.max_backoff = max_backoff

    async def launches(self) -> AsyncIterator[TokenLaunch]:
        delay = 0.5
        while True:
            try:
                async with connect(
                    self.url, ping_interval=20, ping_timeout=20, close_timeout=5,
                    max_size=1_048_576, open_timeout=10,
                ) as ws:
                    await ws.send(json.dumps({"method": "subscribeNewToken"}))
                    delay = 0.5
                    async for raw in ws:
                        try:
                            payload = json.loads(raw)
                            token = TokenLaunch.model_validate(payload)
                            yield token
                        except (ValueError, TypeError) as exc:
                            log.debug("Ignoring unrecognized feed message: %s", exc)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning("Feed disconnected (%s); retrying in %.1fs", exc, delay)
                await asyncio.sleep(delay + random.uniform(0, delay * 0.15))
                delay = min(delay * 2, self.max_backoff)
