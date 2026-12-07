"""Pure price maths (no Home Assistant imports, so it is unit-testable).

All spot values are öre/kWh excluding VAT. Results are returned in öre/kWh;
`display()` converts to the user's unit and VAT preference.
"""

from __future__ import annotations

from typing import Mapping

from .const import (
    CONF_LEVEL_CHEAP,
    CONF_LEVEL_EXPENSIVE,
    CONF_LEVEL_NORMAL,
    LEVELS,
    CONF_ENERGY_TAX,
    CONF_GRID_ORE,
    CONF_GRID_PRESET,
    CONF_GRID_MONTHLY,
    CONF_CONTRACT_MONTHLY,
    GRID_PRESETS,
    CONF_MARKUP_KVARTSPRIS,
    CONF_MARKUP_RORLIGT,
    DEFAULTS,
    FIXED_KEYS,
    UNIT_SEK,
    VAT,
)


def opt(options: Mapping, key: str):
    return options.get(key, DEFAULTS[key])


def rorligt(month_avg_spot: float, options: Mapping) -> float:
    """Straight monthly mean of every quarter's spot price + markup, incl. VAT."""
    return (month_avg_spot + float(opt(options, CONF_MARKUP_RORLIGT))) * VAT


def kvartspris(spot_now: float, options: Mapping) -> float:
    """Spot price for the current quarter + markup, incl. VAT."""
    return (spot_now + float(opt(options, CONF_MARKUP_KVARTSPRIS))) * VAT


def fixed(contract: str, options: Mapping) -> float:
    """Fixed contracts (price incl. VAT as published)."""
    return float(opt(options, FIXED_KEYS[contract]))


def mix(month_avg_spot: float, options: Mapping) -> float:
    """Half of the consumption at the 1-year fixed price, half at the variable price."""
    return (fixed("fast_1y", options) + rorligt(month_avg_spot, options)) / 2


def contract_price(contract: str, spot_now: float | None, month_avg: float | None, options: Mapping) -> float | None:
    """Price in öre/kWh incl. VAT, or None when the inputs are not available yet."""
    if contract in FIXED_KEYS:
        return fixed(contract, options)
    if contract == "kvartspris":
        return None if spot_now is None else kvartspris(spot_now, options)
    if month_avg is None:
        return None
    return rorligt(month_avg, options) if contract == "rorligt" else mix(month_avg, options)


def display(value_ore_incl_vat: float | None, include_vat: bool, unit: str) -> float | None:
    """Convert öre/kWh incl. VAT to the unit and VAT mode the user picked."""
    if value_ore_incl_vat is None:
        return None
    v = value_ore_incl_vat if include_vat else value_ore_incl_vat / VAT
    return round(v / 100, 4) if unit == UNIT_SEK else round(v, 2)


def spot_display(spot_ore_ex_vat: float | None, include_vat: bool, unit: str) -> float | None:
    if spot_ore_ex_vat is None:
        return None
    return display(spot_ore_ex_vat * VAT, include_vat, unit)


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def grid(options: Mapping) -> tuple[float, float]:
    """(öre/kWh incl. VAT, kr/month) for the grid fee: a preset wins over typed numbers."""
    preset = opt(options, CONF_GRID_PRESET)
    if preset in GRID_PRESETS:
        return GRID_PRESETS[preset]
    return float(opt(options, CONF_GRID_ORE)), float(opt(options, CONF_GRID_MONTHLY))


def grid_and_tax(options: Mapping) -> float:
    """Variable per-kWh extras (grid transfer fee + energy tax), öre/kWh incl. VAT."""
    return grid(options)[0] + float(opt(options, CONF_ENERGY_TAX))


def all_in(price_incl_vat: float | None, options: Mapping) -> float | None:
    """Contract price + grid transfer fee + energy tax (öre/kWh incl. VAT)."""
    return None if price_incl_vat is None else price_incl_vat + grid_and_tax(options)


def monthly_fees(options: Mapping) -> dict[str, float]:
    """Fixed monthly fees in kr incl. VAT: the electricity contract and the grid."""
    return {"contract": float(opt(options, CONF_CONTRACT_MONTHLY)), "grid": grid(options)[1]}


def level(price_ore_incl_vat: float | None, options: Mapping) -> str | None:
    """cheap / normal / expensive / very_expensive for a price in öre/kWh incl. VAT."""
    if price_ore_incl_vat is None:
        return None
    limits = (
        float(opt(options, CONF_LEVEL_CHEAP)),
        float(opt(options, CONF_LEVEL_NORMAL)),
        float(opt(options, CONF_LEVEL_EXPENSIVE)),
    )
    for name, limit in zip(LEVELS, limits):
        if price_ore_incl_vat <= limit:
            return name
    return LEVELS[-1]
