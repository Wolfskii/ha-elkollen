"""Constants for El-kontrollen."""

DOMAIN = "el_kontrollen"
CARD_URL = "/el_kontrollen/el-kontrollen-card.js"

CONF_AREA = "area"
CONF_CONTRACTS = "contracts"
CONF_PLACE = "place"
CONF_CODE = "code"
CONF_ENERGY_TAX = "energy_tax"
CONF_GRID_PRESET = "grid_preset"
CONF_GRID_ORE = "grid_fee_ore"
CONF_GRID_MONTHLY = "grid_fee_monthly"
CONF_CONTRACT_MONTHLY = "contract_fee_monthly"
CONF_LEVEL_CHEAP = "level_cheap"
CONF_LEVEL_NORMAL = "level_normal"
CONF_LEVEL_EXPENSIVE = "level_expensive"
CONF_UNIT = "unit"
CONF_VAT = "include_vat"
CONF_MARKUP_RORLIGT = "markup_rorligt"
CONF_MARKUP_KVARTSPRIS = "markup_kvartspris"
CONF_FIXED_FAST_1Y = "fixed_fast_1y"
CONF_FIXED_VINTERSAKRA_3M = "fixed_vintersakra_3m"
CONF_FIXED_VINTERSAKRA_6M = "fixed_vintersakra_6m"

AREAS = ["SE1", "SE2", "SE3", "SE4"]
DEFAULT_AREA = "SE3"

# Every Göteborg Energi contract type for private customers.
CONTRACTS = ["rorligt", "kvartspris", "mix", "fast_1y", "vintersakra_3m", "vintersakra_6m"]
DEFAULT_CONTRACTS = ["rorligt", "kvartspris"]

UNIT_ORE = "ore"
UNIT_SEK = "sek"

VAT = 1.25  # 25 % Swedish VAT on electricity

# Markups are öre/kWh excluding VAT (påslag + rörliga kostnader). Fixed prices are
# öre/kWh including VAT, exactly as shown on goteborgenergi.se. Defaults were derived from
# the public price comparison on the website; contracts change, so they are editable.
DEFAULTS = {
    CONF_MARKUP_RORLIGT: 15.65,
    CONF_MARKUP_KVARTSPRIS: 10.89,
    CONF_FIXED_FAST_1Y: 151.50,
    CONF_FIXED_VINTERSAKRA_3M: 215.63,
    CONF_FIXED_VINTERSAKRA_6M: 172.63,
    CONF_UNIT: UNIT_ORE,
    CONF_VAT: True,
    CONF_ENERGY_TAX: 45.0,  # öre/kWh incl. VAT, 2026 standard rate (reduced in parts of northern Sweden)
    CONF_GRID_PRESET: "none",
    CONF_GRID_ORE: 0.0,
    CONF_GRID_MONTHLY: 0.0,
    CONF_CONTRACT_MONTHLY: 0.0,
    # Price-level colours (öre/kWh incl. VAT): up to CHEAP = green, up to NORMAL = yellow,
    # up to EXPENSIVE = orange, above = red. Tune them to what feels cheap to you.
    CONF_LEVEL_CHEAP: 75.0,
    CONF_LEVEL_NORMAL: 150.0,
    CONF_LEVEL_EXPENSIVE: 250.0,
}

LEVELS = ["cheap", "normal", "expensive", "very_expensive"]

# Grid-fee presets for Göteborg Energi Nät (2026 price list, incl. VAT): (öre/kWh, kr/month).
# House customers also pay a power fee (kr/kW of the monthly top-3 hours) that is not modelled.
GRID_PRESETS = {
    "goteborg_apartment": (37.5, 132.5),
    "goteborg_house": (23.0, 205.0),
}
BOIO_KOMMUN_URL = "https://boio.se/el/api/v1/kommun/{code}"

# contract -> option key holding its fixed price (incl. VAT)
FIXED_KEYS = {
    "fast_1y": CONF_FIXED_FAST_1Y,
    "vintersakra_3m": CONF_FIXED_VINTERSAKRA_3M,
    "vintersakra_6m": CONF_FIXED_VINTERSAKRA_6M,
}

API_URL = "https://www.elprisetjustnu.se/api/v1/prices/{y}/{m:02d}-{d:02d}_{area}.json"
