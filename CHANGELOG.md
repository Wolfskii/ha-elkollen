# Changelog

## 0.2.0
- Card options: `layout` (list, or grid tiles for wide panel views), `chart_days`, `chart_height`, `show_header`, `show_descriptions`, `show_stats` and `show_legend`; all are in the visual card editor.
- New panel-layout screenshot, and the preview is now clearly labelled as sample data.
- The card is reloaded automatically after an update (the version is read from the manifest).

## 0.1.0
- First release: live spot price for any Swedish price area (SE1-SE4). Find yours by typing a city or municipality (all 290 are built in), or add one entry per area.
- Per-contract prices: Rörligt, Kvartspris, Mix, Fast 1 year, Vintersäkra 3 and 6 months. Choose which to track; prices, VAT and unit (öre/kWh or SEK/kWh) are configurable.
- Optional extras: energy tax (fetched per municipality), grid fee (Göteborg grid presets or your own values) and monthly fees, shown as an all-in price per kWh.
- Price colours (green / yellow / orange / red) with adjustable limits, on the card and as a *Price level* sensor.
- Lovelace card with contract prices and a quarter-hour price chart, English and Swedish.
