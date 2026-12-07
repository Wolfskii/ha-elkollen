/* Elkollen electricity prices - custom:elkollen-card
 * Shows the price you pay right now for the contract types you pick, plus a quarter-hour price chart.
 * Config:
 *   entity:       sensor.<...>_spot_price   (optional, found automatically)
 *   area:         SE1 | SE2 | SE3 | SE4     (optional; picks that price area when you track several)
 *   contracts:    [rorligt, kvartspris, mix, fast_1y, vintersakra_3m, vintersakra_6m]   (default: all that exist)
 *   title:        heading (default "Electricity price" / "Elpris")
 *   all_in:       false to hide the "incl. grid fee and tax" line (default true)
 *   colours:      false to turn off the green-to-red price colours (default true)
 *   chart:        false to hide the price chart (default true)
 *   chart_series: auto | spot | kvartspris   (default auto: kvartspris if you track it, otherwise spot)
 *   chart_days:   both | today               (default both: today and tomorrow when published)
 *   chart_height: chart height in px         (default 110)
 *   layout:       list | grid                (default list; grid shows each contract as a tile, good for wide panels)
 *   show_header:        false to hide the big headline price      (default true)
 *   show_descriptions:  false to hide the grey contract captions   (default true)
 *   show_stats:         false to hide spot price / today low-avg-high (default true)
 *   show_legend:        false to hide the colour legend            (default true)
 */
const LEVEL_COLOR = { cheap: '#3fb950', normal: '#e8c547', expensive: '#f0883e', very_expensive: '#e5484d' };
const ORDER = ['rorligt', 'kvartspris', 'mix', 'fast_1y', 'vintersakra_3m', 'vintersakra_6m'];

const I18N = {
  en: {
    title: 'Electricity price', now: 'Now', unitOre: 'öre/kWh', unitSek: 'SEK/kWh', estimate: 'estimate',
    names: { rorligt: 'Rörligt', kvartspris: 'Kvartspris', mix: 'Mix', fast_1y: 'Fast 1 year', vintersakra_3m: 'Vintersäkra 3 months', vintersakra_6m: 'Vintersäkra 6 months' },
    sub: {
      rorligt: 'Monthly average, no binding period', kvartspris: 'Changes every 15 minutes, no binding period',
      mix: 'Half fixed, half variable', fast_1y: 'Fixed price, 1 year binding', vintersakra_3m: 'Fixed price for 3 months', vintersakra_6m: 'Fixed price for 6 months',
    },
    lastMonth: 'last month', levels: { cheap: 'Cheap', normal: 'Normal', expensive: 'Expensive', very_expensive: 'Very expensive' }, colour: 'Colour by price level', allIn: 'incl. grid fee and tax', fees: 'Fixed fees', perMonth: 'kr/month', contractFee: 'contract', gridFee: 'grid', spot: 'Spot price', today: 'Today', low: 'low', high: 'high', avg: 'avg', tomorrow: 'Tomorrow',
    none: 'No price sensors found. Add the Elkollen integration.', noData: 'Waiting for prices…',
    edTitle: 'Title (optional)', edEntity: 'Spot price sensor (optional)', edContracts: 'Contracts to show', edChart: 'Show price chart', edLayout: 'Layout', layList: 'List', layGrid: 'Tiles (for wide panels)', edDays: 'Chart days', daysBoth: 'Today and tomorrow', daysToday: 'Today only', edHeight: 'Chart height (px)', edHeader: 'Show big headline price', edDesc: 'Show contract descriptions', edStats: 'Show spot price and today low/avg/high', edLegend: 'Show colour legend', edColour: 'Colour prices by level (green to red)', edAllIn: 'Show price incl. grid fee and tax', edSeries: 'Chart shows',
    auto: 'Automatic', series_spot: 'Spot price', series_kvartspris: 'Kvartspris (spot + markup)',
  },
  sv: {
    title: 'Elpris', now: 'Nu', unitOre: 'öre/kWh', unitSek: 'kr/kWh', estimate: 'uppskattning',
    names: { rorligt: 'Rörligt', kvartspris: 'Kvartspris', mix: 'Mix', fast_1y: 'Fast 1 år', vintersakra_3m: 'Vintersäkra 3 månader', vintersakra_6m: 'Vintersäkra 6 månader' },
    sub: {
      rorligt: 'Månadspris, ingen bindningstid', kvartspris: 'Ändras var 15:e minut, ingen bindningstid',
      mix: 'Hälften fast, hälften rörligt', fast_1y: 'Fast pris, 1 års bindningstid', vintersakra_3m: 'Fast pris i 3 månader', vintersakra_6m: 'Fast pris i 6 månader',
    },
    lastMonth: 'förra månaden', levels: { cheap: 'Billigt', normal: 'Normalt', expensive: 'Dyrt', very_expensive: 'Mycket dyrt' }, colour: 'Färga efter prisnivå', allIn: 'inkl. nät och skatt', fees: 'Fasta avgifter', perMonth: 'kr/månad', contractFee: 'avtal', gridFee: 'elnät', spot: 'Spotpris', today: 'Idag', low: 'lägst', high: 'högst', avg: 'snitt', tomorrow: 'Imorgon',
    none: 'Inga prissensorer hittades. Lägg till integrationen Elkollen.', noData: 'Väntar på priser…',
    edTitle: 'Rubrik (valfritt)', edEntity: 'Spotprissensor (valfritt)', edContracts: 'Avtal att visa', edChart: 'Visa prisdiagram', edLayout: 'Layout', layList: 'Lista', layGrid: 'Rutor (för breda paneler)', edDays: 'Dagar i diagrammet', daysBoth: 'Idag och imorgon', daysToday: 'Bara idag', edHeight: 'Diagramhöjd (px)', edHeader: 'Visa stort rubrikpris', edDesc: 'Visa avtalsbeskrivningar', edStats: 'Visa spotpris och dagens lägsta/snitt/högsta', edLegend: 'Visa färgförklaring', edColour: 'Färga priser efter nivå (grönt till rött)', edAllIn: 'Visa pris inkl. nät och skatt', edSeries: 'Diagrammet visar',
    auto: 'Automatiskt', series_spot: 'Spotpris', series_kvartspris: 'Kvartspris (spot + påslag)',
  },
};

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tr = (hass) => I18N[((hass && hass.language) || 'en').toLowerCase().startsWith('sv') ? 'sv' : 'en'];
const locale = (hass) => ((hass && hass.language) || 'en');

function findSpot(hass, wanted, area) {
  if (wanted && hass.states[wanted]) return hass.states[wanted];
  return Object.values(hass.states).find((s) => s.attributes && s.attributes.integration === 'elkollen' && s.attributes.contract === 'spot' && (!area || s.attributes.area === area));
}

class ElkollenCard extends HTMLElement {
  setConfig(config) {
    this._config = { chart: true, chart_series: 'auto', chart_days: 'both', chart_height: 110, layout: 'list', show_header: true, show_descriptions: true, show_stats: true, show_legend: true, all_in: true, colours: true, ...config };
    if (!this.shadowRoot) this.attachShadow({ mode: 'open' });
    this._render();
  }
  set hass(hass) { this._hass = hass; this._render(); }
  getCardSize() { return 5; }
  getLayoutOptions() { return { grid_columns: 6, grid_min_columns: 3 }; }
  static getStubConfig() { return { type: 'custom:elkollen-card' }; }
  static getConfigElement() { return document.createElement('elkollen-card-editor'); }
  connectedCallback() { this._t = setInterval(() => this._render(), 60000); }
  disconnectedCallback() { clearInterval(this._t); }

  _fmt(v, unit) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return '–';
    const dec = unit === 'sek' ? 3 : 1;
    return Number(v).toLocaleString(locale(this._hass), { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }

  _fmt1(v) { return Number(v).toLocaleString(locale(this._hass), { minimumFractionDigits: 0, maximumFractionDigits: 2 }); }

  _chart(spot, series, T) {
    const pts = [...(spot.attributes.today || []), ...(this._config.chart_days === 'today' ? [] : (spot.attributes.tomorrow || []))]
      .map((p) => ({ t: new Date(p.s), v: Number(p[series]), l: p[series === 'q' ? 'ql' : 'pl'] })).filter((p) => !Number.isNaN(p.v));
    if (pts.length < 2) return '';
    const vals = pts.map((p) => p.v);
    const lo = Math.min(0, ...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
    const now = Date.now();
    const n = pts.length, H = 100;
    const bars = pts.map((p, i) => {
      const h = Math.max(1.5, ((p.v - lo) / span) * H);
      const cls = this._config.colours === false ? 'mid' : (p.l || 'normal');
      const cur = p.t.getTime() <= now && now < p.t.getTime() + 900000;
      const past = p.t.getTime() + 900000 <= now;
      const label = p.t.toLocaleString(locale(this._hass), { weekday: 'short', hour: '2-digit', minute: '2-digit' });
      return `<rect class="b ${cls}${cur ? ' cur' : ''}${past ? ' past' : ''}" x="${i}" y="${H - h}" width="0.82" height="${h}"><title>${esc(label)}: ${esc(this._fmt(p.v, spot.attributes.unit))}</title></rect>`;
    }).join('');
    const ticks = pts.map((p, i) => ({ p, i })).filter(({ p }) => p.t.getMinutes() === 0 && p.t.getHours() % 6 === 0)
      .map(({ p, i }) => {
        const h = p.t.getHours();
        const txt = h === 0 ? p.t.toLocaleDateString(locale(this._hass), { weekday: 'short' }) : String(h).padStart(2, '0');
        return `<span class="tick${h === 0 ? ' day' : ''}" style="left:${(i / n) * 100}%">${esc(txt)}</span>`;
      }).join('');
    const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
    const avgY = H - ((avg - lo) / span) * H;
    return `<div class="chart"><svg style="height:${Number(this._config.chart_height) || 110}px" viewBox="0 0 ${n} ${H}" preserveAspectRatio="none">${bars}<line class="avg" x1="0" x2="${n}" y1="${avgY}" y2="${avgY}"/></svg><div class="ticks">${ticks}</div></div>`;
  }

  _render() {
    if (!this._config || !this._hass || !this.shadowRoot) return;
    const T = tr(this._hass), cfg = this._config;
    const spot = findSpot(this._hass, cfg.entity, cfg.area);
    if (!spot) { this.shadowRoot.innerHTML = `<ha-card><div style="padding:16px">${esc(T.none)}</div></ha-card>`; return; }
    const area = spot.attributes.area, unit = spot.attributes.unit || 'ore';
    const all = Object.values(this._hass.states).filter((s) => s.attributes && s.attributes.integration === 'elkollen' && s.attributes.area === area);
    const by = Object.fromEntries(all.map((s) => [s.attributes.contract, s]));
    const wanted = (cfg.contracts && cfg.contracts.length ? cfg.contracts : ORDER).filter((c) => by[c]);
    const unitTxt = unit === 'sek' ? T.unitSek : T.unitOre;
    const colours = cfg.colours !== false;
    const dot = (s) => (colours && LEVEL_COLOR[s.attributes.level] ? `<i class="dot" style="background:${LEVEL_COLOR[s.attributes.level]}" title="${esc(T.levels[s.attributes.level])}"></i>` : '');
    const rows = wanted.map((c) => {
      const s = by[c], est = s.attributes.estimate;
      const prev = c === 'rorligt' && by.rorligt_prev_month && by.rorligt_prev_month.state !== 'unavailable'
        ? ` · ${esc(T.lastMonth)} ${esc(this._fmt(by.rorligt_prev_month.state, unit))}` : '';
      return `<div class="row"><div class="what"><div class="name">${esc(T.names[c])}${est ? `<span class="est">${esc(T.estimate)}</span>` : ''}</div>
        <div class="sub">${cfg.show_descriptions === false ? esc(prev.replace(/^ · /, '')) : esc(T.sub[c]) + prev}</div></div>
        <div class="price"><span class="v">${dot(s)}${esc(this._fmt(s.state, unit))}</span><span class="u">${esc(unitTxt)}</span>
        ${cfg.all_in !== false && s.attributes.all_in != null ? `<div class="allin">${esc(this._fmt(s.attributes.all_in, unit))} ${esc(unitTxt)} ${esc(T.allIn)}</div>` : ''}</div></div>`;
    }).join('');
    const head = wanted.length ? by[wanted[0]] : spot;
    const today = (spot.attributes.today || []).map((p) => Number(p.p)).filter((v) => !Number.isNaN(v));
    const stat = (label, v) => `<div class="stat"><div class="l">${esc(label)}</div><div class="n">${esc(this._fmt(v, unit))}</div></div>`;
    const stats = cfg.show_stats !== false && today.length ? `<div class="stats">${stat(T.spot, spot.state)}${stat(`${T.today} ${T.low}`, Math.min(...today))}${stat(`${T.today} ${T.avg}`, today.reduce((a, b) => a + b, 0) / today.length)}${stat(`${T.today} ${T.high}`, Math.max(...today))}</div>` : '';
    let series = cfg.chart_series === 'spot' ? 'p' : cfg.chart_series === 'kvartspris' ? 'q' : (by.kvartspris ? 'q' : 'p');
    const chart = cfg.chart === false ? '' : this._chart(spot, series, T);
    const f0 = wanted.length ? by[wanted[0]].attributes : {};
    const parts = [];
    if (Number(f0.monthly_fee_contract) > 0) parts.push(`${T.contractFee} ${this._fmt1(f0.monthly_fee_contract)}`);
    if (Number(f0.monthly_fee_grid) > 0) parts.push(`${T.gridFee} ${this._fmt1(f0.monthly_fee_grid)}`);
    const fees = cfg.all_in !== false && parts.length ? `<div class="fees">${esc(T.fees)}: ${esc(parts.join(' + '))} ${esc(T.perMonth)}</div>` : '';
    const legend = `<div class="legend">${Object.keys(LEVEL_COLOR).map((k) => `<span><i style="background:${LEVEL_COLOR[k]}"></i>${esc(T.levels[k])}</span>`).join('')}</div>`;
    const title = cfg.title || T.title;
    this.shadowRoot.innerHTML = `<style>
      :host { display:block; }
      ha-card { padding:20px 22px 16px; }
      .top { display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }
      .title { font-size:1.05em; font-weight:500; color:var(--secondary-text-color); }
      .area { margin-left:8px; font-size:.75em; padding:2px 8px; border-radius:10px; background:var(--divider-color); color:var(--secondary-text-color); }
      .big { text-align:right; }
      .big .v { font-size:2.6em; font-weight:600; line-height:1; letter-spacing:-.02em; color:var(--primary-text-color); }
      .big .u { margin-left:6px; color:var(--secondary-text-color); font-size:.95em; }
      .big .l { color:var(--secondary-text-color); font-size:.85em; margin-top:4px; }
      .rows { margin-top:14px; }
      .row { display:flex; justify-content:space-between; align-items:center; gap:12px; padding:12px 0; border-top:1px solid var(--divider-color); }
      .name { font-size:1.1em; font-weight:500; color:var(--primary-text-color); }
      .est { margin-left:8px; font-size:.7em; font-weight:400; padding:1px 7px; border-radius:9px; border:1px solid var(--divider-color); color:var(--secondary-text-color); vertical-align:middle; }
      .sub { font-size:.85em; color:var(--secondary-text-color); margin-top:2px; }
      .price { white-space:nowrap; text-align:right; }
      .price .v { font-size:1.5em; font-weight:600; color:var(--primary-text-color); }
      .price .u { margin-left:5px; font-size:.8em; color:var(--secondary-text-color); }
      .rows.grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:12px; }
      .rows.grid .row { flex-direction:column; align-items:flex-start; border:1px solid var(--divider-color); border-radius:12px; padding:14px 16px; }
      .rows.grid .price { text-align:left; margin-top:8px; }
      .allin { font-size:.78em; color:var(--secondary-text-color); margin-top:2px; }
      .fees { margin-top:8px; font-size:.8em; color:var(--secondary-text-color); }
      .stats { display:flex; flex-wrap:wrap; gap:6px 24px; margin-top:6px; padding-top:12px; border-top:1px solid var(--divider-color); }
      .stat .l { font-size:.75em; color:var(--secondary-text-color); } .stat .n { font-size:1.05em; font-weight:500; color:var(--primary-text-color); }
      .chart { position:relative; margin-top:14px; }
      svg { width:100%; height:110px; display:block; }
      .b { fill:var(--secondary-text-color); } .b.cheap { fill:#3fb950; } .b.normal { fill:#e8c547; } .b.expensive { fill:#f0883e; } .b.very_expensive { fill:#e5484d; } .b.mid { fill:var(--secondary-text-color); }
      .legend { display:flex; flex-wrap:wrap; gap:4px 16px; margin-top:8px; font-size:.75em; color:var(--secondary-text-color); } .legend i { display:inline-block; width:.7em; height:.7em; border-radius:50%; margin-right:5px; }
      .dot { display:inline-block; width:.55em; height:.55em; border-radius:50%; margin-right:.4em; vertical-align:middle; }
      .b.past { opacity:.4; } .b.cur { opacity:1; stroke:var(--primary-text-color); stroke-width:.25; vector-effect:non-scaling-stroke; }
      .avg { stroke:var(--secondary-text-color); stroke-width:1; stroke-dasharray:4 4; vector-effect:non-scaling-stroke; opacity:.7; }
      .ticks { position:relative; height:1.4em; margin-top:4px; }
      .tick { position:absolute; transform:translateX(-50%); font-size:.72em; color:var(--secondary-text-color); } .tick.day { font-weight:600; transform:none; }
    </style>
    <ha-card><div class="top"><div class="title">${esc(title)}<span class="area">${esc(area)}</span></div>
      ${cfg.show_header === false ? '' : `<div class="big"><span class="v">${dot(head)}${esc(this._fmt(head.state, unit))}</span><span class="u">${esc(unitTxt)}</span>
      <div class="l">${esc(T.now)}${wanted.length ? ' · ' + esc(T.names[wanted[0]]) : ''}</div></div>`}</div>
      <div class="rows${cfg.layout === 'grid' ? ' grid' : ''}">${rows}</div>${fees}${stats}${chart}${chart && colours && cfg.show_legend !== false ? legend : ''}</ha-card>`;
  }
}
customElements.define('elkollen-card', ElkollenCard);

class ElkollenCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._draw(); }
  set hass(hass) { this._hass = hass; this._draw(); }
  _draw() {
    if (!this._config || !this._hass) return;
    const T = tr(this._hass);
    if (!this._form) {
      this._form = document.createElement('ha-form');
      this._form.computeLabel = (s) => T[s.label_key] || s.name;
      this._form.addEventListener('value-changed', (ev) => {
        this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: { ...this._config, ...ev.detail.value } }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: 'title', label_key: 'edTitle', selector: { text: {} } },
      { name: 'entity', label_key: 'edEntity', selector: { entity: { domain: 'sensor', integration: 'elkollen' } } },
      { name: 'contracts', label_key: 'edContracts', selector: { select: { multiple: true, mode: 'list', options: ORDER.map((c) => ({ value: c, label: T.names[c] })) } } },
      { name: 'all_in', label_key: 'edAllIn', selector: { boolean: {} } },
      { name: 'colours', label_key: 'edColour', selector: { boolean: {} } },
      { name: 'layout', label_key: 'edLayout', selector: { select: { mode: 'dropdown', options: [{ value: 'list', label: T.layList }, { value: 'grid', label: T.layGrid }] } } },
      { name: 'show_header', label_key: 'edHeader', selector: { boolean: {} } },
      { name: 'show_descriptions', label_key: 'edDesc', selector: { boolean: {} } },
      { name: 'show_stats', label_key: 'edStats', selector: { boolean: {} } },
      { name: 'chart', label_key: 'edChart', selector: { boolean: {} } },
      { name: 'chart_days', label_key: 'edDays', selector: { select: { mode: 'dropdown', options: [{ value: 'both', label: T.daysBoth }, { value: 'today', label: T.daysToday }] } } },
      { name: 'chart_height', label_key: 'edHeight', selector: { number: { min: 60, max: 400, step: 10, mode: 'box' } } },
      { name: 'show_legend', label_key: 'edLegend', selector: { boolean: {} } },
      { name: 'chart_series', label_key: 'edSeries', selector: { select: { mode: 'dropdown', options: [{ value: 'auto', label: T.auto }, { value: 'spot', label: T.series_spot }, { value: 'kvartspris', label: T.series_kvartspris }] } } },
    ];
    this._form.data = { chart: true, layout: 'list', chart_days: 'both', chart_height: 110, show_header: true, show_descriptions: true, show_stats: true, show_legend: true, all_in: true, colours: true, chart_series: 'auto', ...this._config };
  }
}
customElements.define('elkollen-card-editor', ElkollenCardEditor);

window.customCards = window.customCards || [];
window.customCards.push({
  type: 'elkollen-card', name: 'Elkollen electricity price',
  description: 'Current price per Swedish electricity contract type plus a quarter-hour price chart', preview: false,
});
