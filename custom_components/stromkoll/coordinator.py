"""Fetching and caching of spot prices; month averages are kept across restarts."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import PriceApiError, PriceClient
from .const import CONF_AREA, DEFAULT_AREA, DOMAIN
from .pricing import mean

_LOGGER = logging.getLogger(__name__)


def _month_start(d: date) -> date:
    return d.replace(day=1)


def _prev_month_start(d: date) -> date:
    return (_month_start(d) - timedelta(days=1)).replace(day=1)


class PriceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """data = {"today": [(start, p)], "tomorrow": [...] | None,
    "month_avg": float | None, "prev_month_avg": float | None}  (p = öre/kWh excl. VAT)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(minutes=10))
        self.entry = entry
        self._client = PriceClient(async_get_clientsession(hass), entry.data.get(CONF_AREA, DEFAULT_AREA))
        self._store: Store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}")
        self._days: dict[str, list[float]] = {}  # "YYYY-MM-DD" -> [sum, count] of published days
        self._loaded = False
        self._today: tuple[date, list] | None = None
        self._tomorrow: tuple[date, list] | None = None

    async def _load(self) -> None:
        if not self._loaded:
            stored = await self._store.async_load() or {}
            self._days = stored.get("days", {})
            self._loaded = True

    def _avg(self, month: date) -> float | None:
        key = month.strftime("%Y-%m")
        total = sum(v[0] for k, v in self._days.items() if k.startswith(key))
        count = sum(v[1] for k, v in self._days.items() if k.startswith(key))
        return total / count if count else None

    async def _async_update_data(self) -> dict[str, Any]:
        await self._load()
        today = dt_util.now().date()
        try:
            if not self._today or self._today[0] != today:
                rows = await self._client.day(today)
                if rows is None:
                    raise UpdateFailed("No prices published for today")
                self._today = (today, rows)
            tomorrow = today + timedelta(days=1)
            if not self._tomorrow or self._tomorrow[0] != tomorrow or not self._tomorrow[1]:
                rows = await self._client.day(tomorrow)
                self._tomorrow = (tomorrow, rows or [])
            changed = False
            # Everything from the start of the previous month up to tomorrow is cached once.
            d = _prev_month_start(today)
            while d <= tomorrow:
                key = d.isoformat()
                if key not in self._days:
                    if d == today:
                        rows = self._today[1]
                    elif d == tomorrow:
                        rows = self._tomorrow[1]
                    else:
                        rows = await self._client.day(d)
                    if rows:
                        self._days[key] = [sum(p for _, p in rows), len(rows)]
                        changed = True
                d += timedelta(days=1)
            if changed:
                keep = _prev_month_start(today).isoformat()
                self._days = {k: v for k, v in self._days.items() if k >= keep}
                await self._store.async_save({"days": self._days})
        except PriceApiError as err:
            raise UpdateFailed(str(err)) from err
        return {
            "today": self._today[1],
            "tomorrow": self._tomorrow[1] if self._tomorrow else [],
            "month_avg": self._avg(today),
            "prev_month_avg": self._avg(_prev_month_start(today)),
        }

    @staticmethod
    def current(rows: list[tuple[datetime, float]], now: datetime) -> tuple[datetime, float] | None:
        """The quarter that contains `now`."""
        best = None
        for start, p in rows:
            if start <= now:
                best = (start, p)
            else:
                break
        if best and now - best[0] < timedelta(minutes=15, seconds=1):
            return best
        return None

    @staticmethod
    def day_stats(rows: list[tuple[datetime, float]]) -> dict[str, float | None]:
        vals = [p for _, p in rows]
        return {"avg": mean(vals), "min": min(vals) if vals else None, "max": max(vals) if vals else None}
