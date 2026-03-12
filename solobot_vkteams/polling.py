from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

import aiohttp

from .bot import Bot
from .enums import EventType
from .types import Event, parse_event

logger = logging.getLogger(__name__)


class Polling:
    def __init__(self, bot: Bot, poll_time_s: int | None = None):
        self.bot = bot
        self.poll_time_s = poll_time_s or bot.poll_time_s
        self._last_event_id = 0

    async def start(self) -> AsyncIterator[tuple[EventType, Event | dict[str, Any]]]:
        while True:
            try:
                session = await self.bot._get_session()
                params = {
                    "token": self.bot.token,
                    "pollTime": str(self.poll_time_s),
                    "lastEventId": str(self._last_event_id),
                }
                url = f"{self.bot.api_url_base}/events/get"
                timeout = aiohttp.ClientTimeout(total=self.bot.timeout_s + self.poll_time_s)

                async with session.get(
                    url, params=params, timeout=timeout
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        logger.error("Polling HTTP %d: %s", resp.status, text[:200])
                        # Сбрасываем lastEventId при 404 — события могли устареть
                        if resp.status == 404:
                            self._last_event_id = 0
                        await asyncio.sleep(3)
                        continue
                    data: dict[str, Any] = await resp.json(content_type=None)

                if "description" in data and data["description"] == "Invalid token":
                    logger.error("Invalid token!")
                    await asyncio.sleep(5)
                    continue

                events = data.get("events", [])
                if events:
                    self._last_event_id = max(e["eventId"] for e in events)

                for raw_event in events:
                    try:
                        yield parse_event(raw_event)
                    except Exception:
                        logger.exception("Failed to parse event: %s", raw_event)

            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Polling error, retrying in 3s...")
                await asyncio.sleep(3)
