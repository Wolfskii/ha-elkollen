"""Client for the free elprisetjustnu.se day-ahead price API (no key needed)."""

from __future__ import annotations

from datetime import date, datetime
import logging

from aiohttp import ClientError, ClientSession

from .const import API_URL

_LOGGER = logging.getLogger(__name__)


class PriceApiError(Exception):
    """The price service could not be reached or answered with garbage."""


class PriceClient:
    def __init__(self, session: ClientSession, area: str) -> None:
        self._session = session
        self._area = area

    async def day(self, d: date) -> list[tuple[datetime, float]] | None:
        """Quarter-hour spot prices for one day as (start, öre/kWh excl. VAT).

        Returns None when the day is not published yet (tomorrow before ~13:00).
        """
        url = API_URL.format(y=d.year, m=d.month, d=d.day, area=self._area)
        try:
            async with self._session.get(url, timeout=20) as resp:
                if resp.status == 404:
                    return None
                resp.raise_for_status()
                raw = await resp.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise PriceApiError(str(err)) from err
        try:
            return [
                (datetime.fromisoformat(r["time_start"]), float(r["SEK_per_kWh"]) * 100)
                for r in raw
            ]
        except (KeyError, TypeError, ValueError) as err:
            raise PriceApiError(f"Unexpected response: {err}") from err
