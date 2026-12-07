"""Config flow: pick area + contracts, then (optionally) adjust the contract prices."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .places import load_places, search_places
from .const import (
    AREAS,
    CONF_AREA,
    CONF_CONTRACTS,
    CONF_FIXED_FAST_1Y,
    CONF_FIXED_VINTERSAKRA_3M,
    CONF_FIXED_VINTERSAKRA_6M,
    CONF_MARKUP_KVARTSPRIS,
    CONF_MARKUP_RORLIGT,
    CONF_CONTRACT_MONTHLY,
    CONF_ENERGY_TAX,
    CONF_LEVEL_CHEAP,
    CONF_LEVEL_EXPENSIVE,
    CONF_LEVEL_NORMAL,
    CONF_GRID_MONTHLY,
    CONF_GRID_ORE,
    CONF_GRID_PRESET,
    CONF_PLACE,
    CONF_UNIT,
    BOIO_KOMMUN_URL,
    GRID_PRESETS,
    CONF_VAT,
    CONTRACTS,
    DEFAULT_AREA,
    DEFAULT_CONTRACTS,
    DEFAULTS,
    DOMAIN,
    UNIT_ORE,
    UNIT_SEK,
)

ORE = selector.NumberSelector(
    selector.NumberSelectorConfig(min=0, max=1000, step=0.01, unit_of_measurement="öre/kWh", mode="box")
)

# Which price fields each contract needs
FIELDS = {
    "rorligt": [CONF_MARKUP_RORLIGT],
    "mix": [CONF_MARKUP_RORLIGT, CONF_FIXED_FAST_1Y],
    "kvartspris": [CONF_MARKUP_KVARTSPRIS],
    "fast_1y": [CONF_FIXED_FAST_1Y],
    "vintersakra_3m": [CONF_FIXED_VINTERSAKRA_3M],
    "vintersakra_6m": [CONF_FIXED_VINTERSAKRA_6M],
}


def _contracts_selector() -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=CONTRACTS, multiple=True, translation_key="contract", mode=selector.SelectSelectorMode.LIST
        )
    )


def _prices_schema(contracts: list[str], current: dict[str, Any]) -> vol.Schema:
    keys: list[str] = []
    for c in contracts:
        for k in FIELDS[c]:
            if k not in keys:
                keys.append(k)
    schema: dict[Any, Any] = {}
    for k in keys:
        schema[vol.Required(k, default=current.get(k, DEFAULTS[k]))] = ORE
    schema[vol.Required(CONF_VAT, default=current.get(CONF_VAT, DEFAULTS[CONF_VAT]))] = selector.BooleanSelector()
    schema[vol.Required(CONF_UNIT, default=current.get(CONF_UNIT, DEFAULTS[CONF_UNIT]))] = selector.SelectSelector(
        selector.SelectSelectorConfig(options=[UNIT_ORE, UNIT_SEK], translation_key="unit")
    )
    return vol.Schema(schema)


async def _fetch_energy_tax(hass, code: str | None) -> float | None:
    """Energy tax (öre/kWh incl. VAT) for the municipality, from boio.se's open API. None on any problem."""
    if not code:
        return None
    try:
        async with async_get_clientsession(hass).get(BOIO_KOMMUN_URL.format(code=code), timeout=10) as resp:
            resp.raise_for_status()
            return float((await resp.json(content_type=None))["kommun"]["energyTax"]["oreIncVat"])
    except Exception:  # noqa: BLE001 - the tax is only a pre-filled default the user can edit
        return None


def _costs_schema(current: dict[str, Any]) -> vol.Schema:
    ore = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=500, step=0.01, unit_of_measurement="öre/kWh", mode="box")
    )
    kr = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=5000, step=0.01, unit_of_measurement="kr/month", mode="box")
    )
    return vol.Schema(
        {
            vol.Required(CONF_ENERGY_TAX, default=current.get(CONF_ENERGY_TAX, DEFAULTS[CONF_ENERGY_TAX])): ore,
            vol.Required(CONF_GRID_PRESET, default=current.get(CONF_GRID_PRESET, "none")): selector.SelectSelector(
                selector.SelectSelectorConfig(options=["none", *GRID_PRESETS], translation_key="grid_preset")
            ),
            vol.Required(CONF_GRID_ORE, default=current.get(CONF_GRID_ORE, 0.0)): ore,
            vol.Required(CONF_GRID_MONTHLY, default=current.get(CONF_GRID_MONTHLY, 0.0)): kr,
            vol.Required(CONF_CONTRACT_MONTHLY, default=current.get(CONF_CONTRACT_MONTHLY, 0.0)): kr,
        }
    )


def _levels_schema(current: dict[str, Any]) -> vol.Schema:
    ore = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=1000, step=1, unit_of_measurement="öre/kWh", mode="box")
    )
    return vol.Schema(
        {
            vol.Required(k, default=current.get(k, DEFAULTS[k])): ore
            for k in (CONF_LEVEL_CHEAP, CONF_LEVEL_NORMAL, CONF_LEVEL_EXPENSIVE)
        }
    )


class ElKontrollenConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._matches: list[dict[str, Any]] = []
        self._place: dict[str, Any] | None = None
        self._prices: dict[str, Any] = {}
        self._tax: float | None = None

    async def _places(self) -> list[dict[str, Any]]:
        return await self.hass.async_add_executor_job(load_places)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Find the price area by city / municipality, or pick it directly."""
        errors: dict[str, str] = {}
        if user_input is not None:
            query = (user_input.get("search") or "").strip()
            if not query:
                return await self._set_area(user_input[CONF_AREA], None)
            self._matches = search_places(await self._places(), query)
            if not self._matches:
                errors["base"] = "no_place"
            elif len(self._matches) == 1:
                return await self._resolve(self._matches[0])
            else:
                return await self.async_step_pick_place()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional("search", default=""): selector.TextSelector(),
                    vol.Required(CONF_AREA, default=DEFAULT_AREA): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=AREAS, translation_key="area")
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_pick_place(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self._resolve(next(p for p in self._matches if p["n"] == user_input[CONF_PLACE]))
        return self.async_show_form(
            step_id="pick_place",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PLACE): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                {"value": p["n"], "label": f"{p['n']} ({p['c'].replace(' län', '')}) – {', '.join(p['a'])}"}
                                for p in self._matches
                            ]
                        )
                    )
                }
            ),
        )

    async def _resolve(self, place: dict[str, Any]) -> ConfigFlowResult:
        self._place = place
        if len(place["a"]) == 1:
            return await self._set_area(place["a"][0], place["n"])
        return await self.async_step_pick_area()

    async def async_step_pick_area(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A few municipalities lie in two price areas: let the user choose."""
        assert self._place is not None
        if user_input is not None:
            return await self._set_area(user_input[CONF_AREA], self._place["n"])
        return self.async_show_form(
            step_id="pick_area",
            description_placeholders={"place": self._place["n"], "areas": " / ".join(self._place["a"])},
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_AREA, default=self._place["a"][0]): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=self._place["a"], translation_key="area")
                    )
                }
            ),
        )

    async def _set_area(self, area: str, place: str | None) -> ConfigFlowResult:
        await self.async_set_unique_id(area)
        self._abort_if_unique_id_configured()
        self._data = {CONF_AREA: area}
        if place:
            self._data[CONF_PLACE] = place
        code = self._place.get("k") if self._place and place else None
        self._tax = await _fetch_energy_tax(self.hass, code)
        return await self.async_step_contracts()

    async def async_step_contracts(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input[CONF_CONTRACTS]:
                errors["base"] = "no_contract"
            else:
                self._data.update(user_input)
                return await self.async_step_prices()
        return self.async_show_form(
            step_id="contracts",
            data_schema=vol.Schema({vol.Required(CONF_CONTRACTS, default=DEFAULT_CONTRACTS): _contracts_selector()}),
            description_placeholders={"area": self._data[CONF_AREA]},
            errors=errors,
        )

    async def async_step_prices(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._prices = user_input
            return await self.async_step_costs()
        return self.async_show_form(step_id="prices", data_schema=_prices_schema(self._data[CONF_CONTRACTS], {}))

    async def async_step_costs(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._prices = {**self._prices, **user_input}
            return await self.async_step_levels()
        current = {CONF_ENERGY_TAX: self._tax} if self._tax is not None else {}
        return self.async_show_form(step_id="costs", data_schema=_costs_schema(current))

    async def async_step_levels(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            data = dict(self._data)
            title = f"El-kontrollen {data[CONF_AREA]}" + (f" ({data[CONF_PLACE]})" if data.get(CONF_PLACE) else "")
            return self.async_create_entry(title=title, data=data, options={**self._prices, **user_input})
        return self.async_show_form(step_id="levels", data_schema=_levels_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ElKontrollenOptionsFlow()


class ElKontrollenOptionsFlow(OptionsFlow):
    def __init__(self) -> None:
        self._contracts: list[str] = []
        self._prices: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            if not user_input[CONF_CONTRACTS]:
                return self.async_show_form(
                    step_id="init", data_schema=self._schema(user_input[CONF_CONTRACTS]), errors={"base": "no_contract"}
                )
            self._contracts = user_input[CONF_CONTRACTS]
            return await self.async_step_prices()
        return self.async_show_form(step_id="init", data_schema=self._schema(None))

    def _schema(self, selected: list[str] | None) -> vol.Schema:
        current = {**self.config_entry.data, **self.config_entry.options}
        return vol.Schema(
            {vol.Required(CONF_CONTRACTS, default=selected or current.get(CONF_CONTRACTS, DEFAULT_CONTRACTS)): _contracts_selector()}
        )

    async def async_step_prices(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._prices = user_input
            return await self.async_step_costs()
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="prices", data_schema=_prices_schema(self._contracts, current))

    async def async_step_costs(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._prices = {**self._prices, **user_input}
            return await self.async_step_levels()
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="costs", data_schema=_costs_schema(current))

    async def async_step_levels(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            # contracts live in the entry options (they override the data from setup)
            return self.async_create_entry(data={**self._prices, **user_input, CONF_CONTRACTS: self._contracts})
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="levels", data_schema=_levels_schema(current))
