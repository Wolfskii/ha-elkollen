"""Developer tool: build tests/preview.html (the card with real SE3 prices) and screenshot it.

Usage: python tests/make_preview.py <YYYY-MM-DD> <HH:MM> <sv|en> <out.png> <chrome-headless-shell> [card-config-json] [width] [height]
"""
import json, pathlib, subprocess, sys, urllib.request, datetime as dt

day, hhmm, lang, out, chrome = sys.argv[1:6]
card_cfg = sys.argv[6] if len(sys.argv) > 6 else "{}"
width = int(sys.argv[7]) if len(sys.argv) > 7 else 700
height = int(sys.argv[8]) if len(sys.argv) > 8 else 900
LV = lambda v: 'cheap' if v <= 75 else 'normal' if v <= 150 else 'expensive' if v <= 250 else 'very_expensive'
V, MARK_K, MARK_R, GRID, TAX = 1.25, 10.89, 15.65, 37.5, 45.0
ROOT = pathlib.Path(__file__).resolve().parents[1]


def prices(d):
    u = f"https://www.elprisetjustnu.se/api/v1/prices/{d.year}/{d.month:02d}-{d.day:02d}_SE3.json"
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))
    except Exception:
        return []


d0 = dt.date.fromisoformat(day)
today, tomorrow = prices(d0), prices(d0 + dt.timedelta(days=1))
now_iso = f"{day}T{hhmm}"
cur = [r for r in today if r["time_start"][:16] <= now_iso][-1]["SEK_per_kWh"] * 100
month_avg = 189.3
ser = lambda rs: [{"s": r["time_start"], "p": round(r["SEK_per_kWh"] * 100 * V, 2), "q": round((r["SEK_per_kWh"] * 100 + MARK_K) * V, 2), "pl": LV(r["SEK_per_kWh"] * 100 * V), "ql": LV((r["SEK_per_kWh"] * 100 + MARK_K) * V)} for r in rs]
base = {"integration": "elkollen", "area": "SE3", "include_vat": True}
extra = GRID + TAX
rors = (month_avg + MARK_R) * V
kv = (cur + MARK_K) * V
mix = (rors + 151.5) / 2


def st(eid, state, **a):
    return {"entity_id": eid, "state": str(round(state, 2)), "attributes": {**base, "level": LV(state), **a}}


fees = {"monthly_fee_contract": 39, "monthly_fee_grid": 132.5}
states = {
    "sensor.spot": st("sensor.spot", cur * V, contract="spot", today=ser(today), tomorrow=ser(tomorrow), unit="ore"),
    "sensor.r": st("sensor.r", rors, contract="rorligt", estimate=True, all_in=round(rors + extra, 2), **fees),
    "sensor.rp": st("sensor.rp", (185.16 + MARK_R) * V, contract="rorligt_prev_month"),
    "sensor.k": st("sensor.k", kv, contract="kvartspris", all_in=round(kv + extra, 2), **fees),
    "sensor.m": st("sensor.m", mix, contract="mix", estimate=True, all_in=round(mix + extra, 2), **fees),
    "sensor.f": st("sensor.f", 151.5, contract="fast_1y", all_in=151.5 + extra, **fees),
    "sensor.v3": st("sensor.v3", 215.63, contract="vintersakra_3m", all_in=215.63 + extra, **fees),
    "sensor.v6": st("sensor.v6", 172.63, contract="vintersakra_6m", all_in=172.63 + extra, **fees),
}
html = f"""<!doctype html><meta charset=utf-8><body style="margin:0;padding:20px;background:#111;color:#eee;font-family:Roboto,Segoe UI,sans-serif;--primary-text-color:#e1e1e1;--secondary-text-color:#9b9b9b;--divider-color:#2f2f2f">
<style>ha-card{{display:block;background:#1c1c1c;border-radius:12px;max-width:{max(width-40, 300) if width < 1000 else 4000}px}}</style><div id=a></div>
<script src="../custom_components/elkollen/www/elkollen-card.js"></script><script>
const states={json.dumps(states)};
const fixed=new Date('{now_iso}:00+01:00').getTime(); const R=Date; Date=class extends R{{constructor(...a){{ if(a.length) super(...a); else super(fixed); }} static now(){{return fixed}}}};
const c=document.createElement('elkollen-card'); c.setConfig({card_cfg}); c.hass={{states,language:'{lang}'}}; document.getElementById('a').appendChild(c);
</script>"""
p = ROOT / "tests" / "_preview.html"
p.write_text(html, encoding="utf-8")
subprocess.run([chrome, "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files", f"--window-size={width},{height}", f"--screenshot={out}", p.as_uri()], check=True)
p.unlink()
