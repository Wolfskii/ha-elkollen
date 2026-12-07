# Changelog

## 0.1.0
- First release: live spot price for any Swedish price area (SE1–SE4); find yours by typing a city or municipality (all 290 built in), or add one entry per area and per-contract prices for Swedish private contracts: Rörligt, Kvartspris, Mix, Fast 1 year, Vintersäkra 3 and 6 months.
- Choose which contracts to track (and later which to show on the card); prices, VAT and unit (öre/kWh or SEK/kWh) are configurable.
- Lovelace card with the contract prices and a quarter-hour price chart, English and Swedish.
- Optional extras: energy tax (fetched per municipality), grid fee (Göteborg grid presets or your own values) and monthly fees, shown on the card as an all-in price per kWh.
- Price colours (green / yellow / orange / red) with adjustable limits, on the card and as a *Price level* sensor.
- Card options: `layout` (list or grid tiles), `chart_days`, `chart_height`, `show_header`, `show_descriptions`, `show_stats`, `show_legend`; all in the visual editor.
