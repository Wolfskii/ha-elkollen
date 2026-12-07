"""Sensors: the live spot price plus one price sensor per selected contract."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import LEVELS, VAT, CONF_AREA, CONF_CONTRACTS, CONF_UNIT, CONF_VAT, DEFAULT_AREA, DEFAULT_CONTRACTS, DEFAULTS, DOMAIN, UNIT_SEK
from .coordinator import PriceCoordinator
from .pricing import all_in, contract_price, display, grid_and_tax, level, monthly_fees, spot_display

SPOT_SENSORS = ["spot", "spot_next", "spot_avg_today", "spot_min_today", "spot_max_today", "grid_and_tax", "price_level"]
MONTH_SENSORS = ["rorligt_prev_month"]  # only with the "rorligt" contract


def _cfg(entry: ConfigEntry) -> dict[str, Any]:
    return {**DEFAULTS, **entry.data, **entry.options}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: PriceCoordinator = hass.data[DOMAIN][entry.entry_id]
    contracts = list(_cfg(entry).get(CONF_CONTRACTS, DEFAULT_CONTRACTS))
    keys = list(SPOT_SENSORS) + contracts + (MONTH_SENSORS if "rorligt" in contracts else [])
    async_add_entities(PriceSensor(coordinator, entry, k) for k in keys)


class PriceSensor(CoordinatorEntity[PriceCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:lightning-bolt"

    def __init__(self, coordinator: PriceCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        cfg = _cfg(entry)
        self._area = cfg.get(CONF_AREA, DEFAULT_AREA)
        self._vat = bool(cfg[CONF_VAT])
        self._unit = cfg[CONF_UNIT]
        self._opts = cfg
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        if key == "price_level":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(LEVELS)
            self._attr_icon = "mdi:gauge"
        else:
            self._attr_native_unit_of_measurement = "SEK/kWh" if self._unit == UNIT_SEK else "öre/kWh"
            self._attr_suggested_display_precision = 3 if self._unit == UNIT_SEK else 1
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}")},
            name=f"El-kontrollen {self._area}",
            manufacturer="Unofficial",
            model="Electricity prices",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # A new quarter starts every 15 minutes: refresh the displayed values on the boundary.
        self.async_on_remove(
            async_track_time_change(self.hass, self._tick, minute=[0, 15, 30, 45], second=2)
        )

    @callback
    def _tick(self, _now: datetime) -> None:
        self.async_write_ha_state()

    # -- helpers -----------------------------------------------------------------
    @property
    def _data(self) -> dict[str, Any]:
        return self.coordinator.data or {}

    def _now_spot(self) -> float | None:
        cur = PriceCoordinator.current(self._data.get("today", []), dt_util.now())
        return cur[1] if cur else None

    def _next_spot(self) -> float | None:
        now = dt_util.now()
        for start, p in self._data.get("today", []) + self._data.get("tomorrow", []):
            if start > now:
                return p
        return None

    def _day(self, name: str) -> float | None:
        return PriceCoordinator.day_stats(self._data.get("today", [])).get(name)

    def _raw(self) -> float | None:
        """This sensor's price in öre/kWh incl. VAT, before unit/VAT display conversion (None if not a price)."""
        k = self._key
        spot = self._now_spot()
        if k in ("spot", "price_level"):
            return None if spot is None else spot * VAT
        if k == "spot_next":
            nxt = self._next_spot()
            return None if nxt is None else nxt * VAT
        if k.startswith("spot_") and k.endswith("_today"):
            v = self._day(k.split("_")[1])
            return None if v is None else v * VAT
        if k == "grid_and_tax":
            return None
        if k == "rorligt_prev_month":
            return contract_price("rorligt", None, self._data.get("prev_month_avg"), self._opts)
        return contract_price(k, spot, self._data.get("month_avg"), self._opts)

    @property
    def native_value(self) -> float | str | None:
        k = self._key
        if k == "price_level":
            return level(self._raw(), self._opts)
        if k == "spot":
            return spot_display(self._now_spot(), self._vat, self._unit)
        if k == "spot_next":
            return spot_display(self._next_spot(), self._vat, self._unit)
        if k.startswith("spot_") and k.endswith("_today"):
            return spot_display(self._day(k.split("_")[1]), self._vat, self._unit)
        if k == "grid_and_tax":
            return display(grid_and_tax(self._opts), self._vat, self._unit)
        if k == "rorligt_prev_month":
            return display(contract_price("rorligt", None, self._data.get("prev_month_avg"), self._opts), self._vat, self._unit)
        return display(contract_price(k, self._now_spot(), self._data.get("month_avg"), self._opts), self._vat, self._unit)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {"integration": DOMAIN, "area": self._area, "include_vat": self._vat}
        if self._key not in ("grid_and_tax",):
            attrs["level"] = level(self._raw(), self._opts)
        if self._key.startswith("spot") or self._key in ("price_level", "grid_and_tax", "rorligt", "kvartspris", "mix", "fast_1y", "vintersakra_3m", "vintersakra_6m", "rorligt_prev_month"):
            attrs["contract"] = self._key
        if self._key in ("rorligt", "kvartspris", "mix", "fast_1y", "vintersakra_3m", "vintersakra_6m"):
            price = contract_price(self._key, self._now_spot(), self._data.get("month_avg"), self._opts)
            # electricity price + grid transfer fee + energy tax, per kWh
            attrs["all_in"] = display(all_in(price, self._opts), self._vat, self._unit)
            fees = monthly_fees(self._opts)
            attrs["monthly_fee_contract"] = fees["contract"]
            attrs["monthly_fee_grid"] = fees["grid"]
        if self._key == "rorligt" or self._key == "mix":
            attrs["estimate"] = True  # the final monthly mean is only known when the month ends
            attrs["month_average_spot"] = self._data.get("month_avg")
        if self._key == "spot":
            # Quarter-hour series for the card: p = spot, q = spot + kvartspris markup, both incl. VAT mode.
            def series(rows):
                return [
                    {
                        "s": s.isoformat(),
                        "p": spot_display(p, self._vat, self._unit),
                        "q": display(contract_price("kvartspris", p, None, self._opts), self._vat, self._unit),
                        "pl": level(p * VAT, self._opts),
                        "ql": level(contract_price("kvartspris", p, None, self._opts), self._opts),
                    }
                    for s, p in rows
                ]
            attrs["today"] = series(self._data.get("today", []))
            attrs["tomorrow"] = series(self._data.get("tomorrow", []))
            attrs["unit"] = self._unit
        return attrs
