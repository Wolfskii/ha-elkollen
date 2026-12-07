<p align="left"><img src="docs/logo.png" alt="Elkollen" width="140"></p>

# Elkollen – electricity prices for Home Assistant

Live electricity prices for Sweden: contract prices for **Rörligt**, **Kvartspris**, **Mix**, **Fast** and **Vintersäkra**, plus the Nord Pool spot price for **any Swedish price area** (SE1–SE4). Find your area by typing your city or municipality. Includes a ready-made dashboard card. English and Swedish (*svenska*).

> Unofficial. Not affiliated with or endorsed by any electricity supplier or grid company. Spot prices come from the free [elprisetjustnu.se](https://www.elprisetjustnu.se/) service; no account or API key is needed.

![Card preview](docs/card-preview.png)

*Preview with sample data and every contract type ticked. Your card shows only the contracts you track; it fills in as you add more under Configure.*

## What you get

| Contract | How the price is calculated here |
| --- | --- |
| **Rörligt** (monthly price) | Mean of **all** quarter-hour spot prices of the calendar month + markup, + 25 % VAT. While the month is running it is an *estimate* (mean so far); the previous month's final price is a separate sensor. |
| **Kvartspris** | Spot price of the current 15-minute quarter + markup, + 25 % VAT. |
| **Mix** | Half Fast (1 year), half Rörligt. |
| **Fast 1 year**, **Vintersäkra 3 / 6 months** | Fixed prices you enter (as published in your supplier's price list). |

Sensors (one device per price area, e.g. *Elkollen SE3*): spot price now / next quarter / today's average, lowest and highest, plus one sensor per contract you track. Units are öre/kWh (default) or SEK/kWh, with or without VAT.

### Price colours

Like on elprisetjustnu.se, prices are coloured by how expensive they are: **green** (cheap), **yellow** (normal), **orange** (expensive), **red** (very expensive). The card shows a coloured dot next to every price and colours each bar of the chart; a sensor *Price level* (`cheap` / `normal` / `expensive` / `very_expensive`) is available for automations, and every price sensor has a `level` attribute. The limits are öre/kWh **including VAT** (defaults 75 / 150 / 250) and are set in the last setup step; change them under **Configure** to match what feels cheap to you. Turn the colours off in the card with `colours: false`.

### Grid fee, energy tax and monthly fees (optional)

The contract price above is the electricity price only. For an **all-in price per kWh** the setup has a last step for the extras; each contract sensor then also carries an `all_in` attribute and the card shows an "incl. grid fee and tax" line plus your fixed monthly fees:

- **Energy tax** is fetched for your municipality from [boio.se's open API](https://boio.se/el/api) during setup (45 öre/kWh incl. VAT is the 2026 standard rate; some northern municipalities have a reduced rate). You can edit it.
- **Grid fee (elnätsavgift)** depends on your grid owner, so the owner's price list can't be fetched automatically. There are ready-made 2026 price lists for the **Göteborg grid** (apartment: 132.50 kr/month + 37.5 öre/kWh; house up to 63 A: 205 kr/month + 23 öre/kWh), or choose *Own values* and type your owner's transfer fee and monthly fee. A house's power fee (kr/kW of the monthly top-3 hours) is not included. A sensor *Grid fee and energy tax* shows the combined per-kWh amount.
- **Contract monthly fee**: the fixed fee on your electricity contract is not published in a machine-readable way, so enter it from your invoice (0 = ignore).

### About the default prices (please check them)

The markups and fixed prices default to what a public price comparison implied when this was written (Rörligt 15.65 öre/kWh, Kvartspris 10.89 öre/kWh, both excluding VAT; Fast 1 year 151.50, Vintersäkra 3 months 215.63, Vintersäkra 6 months 172.63 öre/kWh including VAT). Offers and markups change, so compare with your own contract or invoice and adjust them under **Configure**.

## Install

1. In Home Assistant open **HACS**, menu **Custom repositories**, add `https://github.com/Wolfskii/ha-elkollen` as type **Integration**, then download **Elkollen**.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Elkollen.**
4. Type your **city or municipality** and the right price area is found for you (all 290 municipalities are built in; the few that lie in two areas ask you to choose). Or leave it empty and pick SE1–SE4 yourself. Then pick the contracts you want to follow (your own contract is just one option) and check the prices.
5. **Several areas?** Add the integration once per area (for example SE3 at home and SE4 for a cabin in Skåne). Each area becomes its own device.
6. Change contracts or prices later under the integration's **Configure**.

## The dashboard card

The card is registered automatically (no resource to add). Add it from the card picker (*Elkollen electricity price*), which has a visual editor for all options below, or in YAML:

```yaml
type: custom:elkollen-card
area: SE3                 # which area's card this is, when you track several
title: Elpris
contracts: [rorligt, kvartspris, mix]
layout: grid
```

| Option | Default | What it does |
| --- | --- | --- |
| `area` / `entity` | first found | Pick the price area (`SE1`–`SE4`) or a specific spot-price sensor. |
| `title` | Electricity price / Elpris | Heading. |
| `contracts` | all you track | Which contracts to show and in which order: `rorligt`, `kvartspris`, `mix`, `fast_1y`, `vintersakra_3m`, `vintersakra_6m`. |
| `layout` | `list` | `list` (rows) or `grid` (each contract as a tile, good for wide panel views). |
| `colours` | `true` | Green-to-red price colours. |
| `all_in` | `true` | The "incl. grid fee and tax" line and fixed monthly fees. |
| `show_header` | `true` | The big headline price. |
| `show_descriptions` | `true` | The grey caption under each contract. |
| `show_stats` | `true` | Spot price and today's low / average / high. |
| `chart` | `true` | The quarter-hour price chart. |
| `chart_series` | `auto` | `auto`, `spot` or `kvartspris`. |
| `chart_days` | `both` | `both` (today and tomorrow, once published about 13:00) or `today`. |
| `chart_height` | `110` | Chart height in pixels. |
| `show_legend` | `true` | The colour legend under the chart. |

The card shows the Home Assistant language (English or Swedish). In a panel view with `layout: grid` and a taller chart it looks like this:

![Panel layout](docs/card-panel.png)

## Development

`python -m unittest discover -s tests` checks the price maths against the numbers in a public price comparison and the city lookup. The municipality-to-area table comes from [boio.se's open API](https://boio.se/el/api).

## På svenska

Integrationen visar aktuellt elpris för svenska elavtal (Rörligt, Kvartspris, Mix, Fast och Vintersäkra) samt spotpriset för ditt elområde, och har ett färdigt kort för dashboarden. Välj vilka avtal du vill följa; kortet visar valfria av dem. Priser exkluderar elnätsavgift, energiskatt och fast månadsavgift. Kontrollera påslag och fasta priser mot ditt avtal under *Konfigurera*.
