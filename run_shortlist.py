"""Run the 10-name shortlist through the engine; emit cards.json and report.html."""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from domain_yield.cards import candidate_from_dict, yield_card

SHORTLIST = [
    dict(domain="WrappingAuto.com", cpc=1.50, volume_global=201000, comp=88, age_year=2009, type="lead", category="auto-wrap", offer_confidence=2),
    dict(domain="TravelingTrailer.com", cpc=0.67, volume_global=110000, comp=100, age_year=2016, type="lead", category="rv", offer_confidence=1),
    dict(domain="FlatTireRepairs.com", cpc=3.28, volume_global=12100, comp=65, age_year=2011, type="lead", category="tire-repair", offer_confidence=3),
    dict(domain="GazeboAndPergola.com", cpc=2.08, volume_global=9900, comp=100, age_year=2011, type="ecom", category="outdoor-structures", offer_confidence=2),
    dict(domain="LeaseAutomobiles.com", cpc=2.66, volume_global=165000, comp=73, age_year=2002, type="lead", category="auto-lease", offer_confidence=2),
    dict(domain="WoodFireSauna.com", cpc=1.36, volume_global=6600, comp=100, age_year=2011, backlinks=14400, type="ecom", category="sauna", offer_confidence=2),
    dict(domain="TreadmillForHome.com", cpc=0.40, volume_global=110000, comp=100, age_year=2011, type="ecom", category="fitness", offer_confidence=2, us_share=0.3),
    dict(domain="BikeRecumbent.com", cpc=0.74, volume_global=110000, comp=100, age_year=2011, type="ecom", category="bikes", offer_confidence=2),
    dict(domain="FoamPolyurethane.com", cpc=0.95, volume_global=90500, comp=78, age_year=2013, type="b2b", category="foam", offer_confidence=1),
    dict(domain="DogPoopScoop.com", cpc=3.73, volume_global=22200, comp=100, age_year=2001, type="lead", category="pet-waste", offer_confidence=2),
]

cards = [yield_card(candidate_from_dict(d)) for d in SHORTLIST]
cards.sort(key=lambda c: -c["composite_score_0_to_5"])
Path("cards.json").write_text(json.dumps(cards, indent=2))

# Football-field chart: low-high bar, mid tick, zero line, for the primary scenario.
W, ROW, LEFT, RIGHT = 920, 44, 200, 40
rows = []
for c in cards:
    sc = c["yield"]["scenarios"]
    key = "affiliate" if "affiliate" in sc else "lead_rent"
    rows.append((c, sc[key]))
lo = min(min(r[1]["low"] for r in rows), -50)
hi = max(max(r[1]["high"] for r in rows), 50)
span = hi - lo
def x(v): return LEFT + (v - lo) / span * (W - LEFT - RIGHT)
H = 70 + ROW * len(rows)
svg = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Monthly net yield range per domain">']
svg.append(f'<line x1="{x(0)}" y1="30" x2="{x(0)}" y2="{H-10}" stroke="#111" stroke-width="2"/>')
svg.append(f'<text x="{x(0)}" y="20" text-anchor="middle" font-size="12" fill="#111">$0 net/month</text>')
for i, (c, s) in enumerate(rows):
    y = 50 + i * ROW
    col = "#0a7d4f" if s["mid"] > 0 and not c["verdict"].startswith("skip") else "#b3261e"
    if c["verdict"].startswith("skip"):
        col = "#8a8a8a"
    svg.append(f'<text x="{LEFT-10}" y="{y+5}" text-anchor="end" font-size="14" fill="#111">{html.escape(c["domain"])}</text>')
    svg.append(f'<rect x="{x(s["low"])}" y="{y-9}" width="{max(2, x(s["high"])-x(s["low"]))}" height="18" rx="3" fill="{col}" opacity="0.35"/>')
    svg.append(f'<line x1="{x(s["mid"])}" y1="{y-13}" x2="{x(s["mid"])}" y2="{y+13}" stroke="{col}" stroke-width="3"/>')
    svg.append(f'<text x="{x(s["high"])+6}" y="{y+5}" font-size="12" fill="#444">{s["low"]:.0f} / {s["mid"]:.0f} / {s["high"]:.0f}</text>')
svg.append("</svg>")

trs = []
for c in cards:
    e = c["economics"]
    trs.append(
        f"<tr><td>{html.escape(c['domain'])}</td><td>{c['type']}</td><td>{c['composite_score_0_to_5']}</td>"
        f"<td>${e['cpc']:.2f}</td><td>{e['epc_to_cpc']}x</td><td>${e['breakeven_payout_per_conversion']:.0f}</td>"
        f"<td>${e['cost_to_5_clients']:,}</td><td>{html.escape(c['verdict'])}</td></tr>")

page = f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Domain Yield: shortlist report</title>
<style>body{{font:16px system-ui;max-width:980px;margin:32px auto;padding:0 16px;color:#111}}
table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}}
.warn{{background:#fff7e0;border-left:4px solid #c68a00;padding:10px 14px;margin:16px 0}}</style>
<h1>Yield range per domain (monthly net of ad spend)</h1>
<p>Bar = low to high scenario, tick = mid. Labels: low / mid / high in USD. Break-even is the $0 line.</p>
<div class=warn><b>Model output, not measured results.</b> Payouts, conversion rates and US-volume share are priors listed in each card's provenance. Replace them with a real offer and log outcomes.</div>
{''.join(svg)}
<h2>Scorecard</h2>
<table><tr><th>Domain</th><th>Type</th><th>Score /5</th><th>CPC</th><th>EPC/CPC</th><th>Break-even $/conv</th><th>Est. cost to 5 clients</th><th>Verdict</th></tr>
{''.join(trs)}</table>
"""
Path("report.html").write_text(page)
for c in cards:
    s = c["yield"]["scenarios"]
    k = "affiliate" if "affiliate" in s else "lead_rent"
    print(f"{c['composite_score_0_to_5']:<5} {c['domain']:<22} {c['type']:<5} epc/cpc={c['economics']['epc_to_cpc']:<5} "
          f"{k} {s[k]['low']}/{s[k]['mid']}/{s[k]['high']}  {c['verdict']}")
