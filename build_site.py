"""Build the DomainDelver static site from the Yield engine.

    python build_site.py            # writes ./site
    BASE_URL=https://domaindelver.com python build_site.py

Everything the site claims is generated from engine output; nothing is hand-typed numbers.
Checkout links live in site/config.js (empty until a Lemon Squeezy store exists).
"""
import html
import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from domain_yield.board import build_rows, render as render_board
from domain_yield.cards import candidate_from_dict, yield_card
from domain_yield import data as ydata

BRAND = "DomainDelver"
BASE = os.environ.get("BASE_URL", "https://domain-yield-board.netlify.app").rstrip("/")
OUT = Path(__file__).parent / "site"
TODAY = date.today().isoformat()

# Names from the 2026-12-15 ExpiredDomains scan. Availability was true at scan time and is NOT rechecked.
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

DISCLAIMER = ("Model output, not measured results. Payout, conversion rate and US-volume share are assumed priors "
              "unless a card says otherwise (see each card's provenance.assumptions). Gates are keyword heuristics, "
              "not legal clearance. Availability was true at scan time and is not rechecked.")

CSS = """
:root{--ink:#111;--paper:#fff;--accent:#0a7d4f;--mute:#666;--line:#e4e4e4;--soft:#f6f5f1}
*{box-sizing:border-box}body{margin:0;font:17px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--paper)}
a{color:var(--accent)}.wrap{max-width:880px;margin:0 auto;padding:0 20px}
nav{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px 14px;padding:16px 0;border-bottom:1px solid var(--line)}
nav b{font-size:18px;letter-spacing:-.2px}nav a{margin-left:14px;white-space:nowrap;text-decoration:none;color:var(--ink);font-size:15px}
h1{font-size:clamp(32px,6vw,52px);line-height:1.08;margin:56px 0 14px;letter-spacing:-1px}
h2{font-size:26px;margin:0 0 10px;letter-spacing:-.4px}section{padding:44px 0;border-top:1px solid var(--line)}
.sub{font-size:20px;color:var(--mute);max-width:620px}.btn{display:inline-block;background:var(--ink);color:#fff;padding:14px 22px;border-radius:8px;text-decoration:none;font-weight:600;margin-top:18px}
.btn.off{background:#bbb;pointer-events:none}
table{border-collapse:collapse;width:100%;font-size:15px;display:block;overflow-x:auto}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left}th{background:var(--soft)}
.chip{font-size:12px;padding:2px 8px;border-radius:99px;background:var(--soft);border:1px solid var(--line)}.chip.live{background:#e6f4ec;border-color:#b9dcc9}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}.card{border:1px solid var(--line);border-radius:10px;padding:18px}
.card h3{margin:0 0 6px}.price{font-size:32px;font-weight:700}.note{background:#fff7e0;border-left:4px solid #c68a00;padding:10px 14px;font-size:14px;margin:20px 0}
code,pre{font:14px ui-monospace,Menlo,monospace;background:var(--soft)}pre{padding:14px;overflow:auto;border-radius:8px}code{padding:1px 5px;border-radius:4px}
footer{padding:36px 0;color:var(--mute);font-size:14px;border-top:1px solid var(--line)}
"""

def head(title, desc, path, extra=""):
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name=description content="{html.escape(desc)}">
<link rel=canonical href="{BASE}{path}">
<link rel=alternate type="application/json" href="{BASE}/data/board.json" title="Yield board (JSON)">
<link rel=alternate type="text/plain" href="{BASE}/llms.txt" title="llms.txt">
<meta property=og:title content="{html.escape(title)}"><meta property=og:description content="{html.escape(desc)}">
<style>{CSS}</style>{extra}</head><body><div class=wrap>
<nav><b><a href="/" style="margin:0">{BRAND}</a></b><span><a href="/board.html">Board</a><a href="/for-agents.html">For Your Agents</a><a href="/#pricing">Pricing</a></span></nav>"""

FOOT = f"""<footer><p>{html.escape(DISCLAIMER)}</p><p>{BRAND} is independent and not affiliated with ExpiredDomains.net, CatchDoms, DataForSEO or NameBio.</p></footer></div></body></html>"""


def build():
    cards = [yield_card(candidate_from_dict(d)) for d in SHORTLIST]
    rows = build_rows(cards)
    (OUT / "data").mkdir(parents=True, exist_ok=True)

    meta = {
        "name": BRAND, "generated": TODAY, "model_version": ydata.MODEL_VERSION,
        "kind": "sample", "disclaimer": DISCLAIMER,
        "units": {"mid": "USD per month net of ad spend (modeled)", "breakeven": "USD per conversion needed for target ROI",
                  "cost5": "USD of ad spend modeled to reach 5 clients", "score": "0-5 composite; higher is better"},
        "source_note": "Inputs are global volume, CPC and COMP from an ExpiredDomains.net list scan on 2026-12-15.",
    }
    (OUT / "data" / "board.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2))
    (OUT / "data" / "cards.json").write_text(json.dumps({"meta": meta, "cards": cards}, indent=2))
    (OUT / "board.html").write_text(render_board(rows))

    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema", "title": "DomainDelver board",
        "type": "object", "required": ["meta", "rows"],
        "properties": {
            "meta": {"type": "object", "required": ["name", "generated", "kind", "disclaimer"]},
            "rows": {"type": "array", "items": {
                "type": "object",
                "required": ["rank", "domain", "type", "score", "verdict", "skip", "epc_cpc", "breakeven", "cost5", "cpc",
                             "low", "mid", "high", "why", "assumed"],
                "properties": {
                    "rank": {"type": "integer", "minimum": 1}, "domain": {"type": "string"},
                    "type": {"enum": ["lead", "b2b", "ecom"]}, "score": {"type": "number", "minimum": 0, "maximum": 5},
                    "verdict": {"type": "string"}, "skip": {"type": "boolean"},
                    "epc_cpc": {"type": "number"}, "breakeven": {"type": "number"}, "cost5": {"type": "number"},
                    "cpc": {"type": "number"}, "low": {"type": "number"}, "mid": {"type": "number"}, "high": {"type": "number"},
                    "why": {"type": "string"}, "assumed": {"type": "string"}}}}}}
    (OUT / "data" / "board.schema.json").write_text(json.dumps(schema, indent=2))

    live = [r for r in rows if not r["skip"]]
    top = live[:5]
    trs = "".join(
        f"<tr><td>{html.escape(r['domain'])}</td><td>{r['score']}</td><td>{r['epc_cpc']}x</td>"
        f"<td>${r['breakeven']:.0f}</td><td>${r['cost5']:,}</td><td>{html.escape(r['verdict'])}</td></tr>" for r in top)

    stages = [("find", "Paste or import an ExpiredDomains-style list", "live", "import_drop_list"),
              ("score", "Hard gates plus a 0-5 rubric", "live", "score_batch"),
              ("estimate yield", "Low/mid/high per use, with assumptions listed", "live", "yield_card_for"),
              ("backorder", "Place the order at your registrar", "not built", "stub only"),
              ("deploy", "Static landing page generator; no hosting automation", "partial", "generate_landing_page"),
              ("log outcomes", "Spend, clicks, conversions, revenue per domain", "live", "log_outcome")]
    stage_rows = "".join(
        f"<tr><td><b>{s}</b></td><td>{d}</td><td><span class='chip {'live' if st=='live' else ''}'>{st}</span></td><td><code>{t}</code></td></tr>"
        for s, d, st, t in stages)

    index = head(f"{BRAND}: know what a domain earns before you buy it",
                 "Yield estimates, break-even math and an outcome ledger for every domain. For people and agents.", "/") + f"""
<h1>Know what a domain earns before you buy it.</h1>
<p class=sub>Yield estimates, break-even payout and a ledger of real outcomes, for every domain. Built for people and for agents.</p>
<a class=btn href="#pricing">Get the Board</a> &nbsp; <a href="/for-agents.html">For your agents &rarr;</a>

<section><h2>Sample: the top {len(top)} of {len(rows)} names</h2>
<p>Each name gets a score, the payout per lead it needs to hit a 25% return, and the ad spend modeled to reach 5 clients.</p>
<div style="overflow:auto"><table><tr><th>Domain</th><th>Score /5</th><th>EPC/CPC</th><th>Break-even $/lead</th><th>Cost to 5 clients</th><th>Verdict</th></tr>{trs}</table></div>
<div class=note>{html.escape(DISCLAIMER)}</div>
<p><a href="/board.html">Open the full sortable board</a> &middot; <a href="/data/board.json">data (JSON)</a></p></section>

<section><h2>What works today</h2>
<div style="overflow:auto"><table><tr><th>Stage</th><th>What it does</th><th>Status</th><th>Tool</th></tr>{stage_rows}</table></div>
<p>Live drop, backlink and keyword feeds are next. Today you supply CPC, volume and COMP from your own list.</p></section>

<section id=pricing><h2>Pricing</h2><p>Launch pricing, subject to change. No free plan beyond the sample above.</p>
<div class=grid>
<div class=card><h3>Preview</h3><div class=price>$0</div><p>The sample board and JSON you see here.</p></div>
<div class=card><h3>Board</h3><div class=price>$39<small>/mo</small></div><p>Full ranked board, filters, saved alerts, CSV/JSON export.</p><a class=btn id=buy-board href="#">Join the Board</a></div>
<div class=card><h3>Agents</h3><div class=price>$49</div><p>1,000 API/MCP calls. Credits, no seat fee.</p><a class=btn id=buy-agents href="#">Get credits</a></div>
</div>
<p style="color:var(--mute);font-size:14px">Checkout is run by Lemon Squeezy. Paid tiers open when the store is connected; until then the buttons stay off rather than going nowhere.</p></section>
{FOOT.replace('</div></body></html>', '')}
</div><script src="/config.js"></script><script>
(function(){{var c=window.DELVER_CHECKOUT||{{}};[["buy-board","board"],["buy-agents","agents"]].forEach(function(p){{
var a=document.getElementById(p[0]);if(!a)return;if(c[p[1]]){{a.href=c[p[1]]}}else{{a.className+=" off";a.textContent="Opens soon"}}}})}})();
</script></body></html>"""
    (OUT / "index.html").write_text(index)
    (OUT / "config.js").write_text("// Paste Lemon Squeezy checkout URLs here. Empty = buttons stay disabled.\nwindow.DELVER_CHECKOUT = { board: \"\", agents: \"\" };\n")

    example = json.dumps({"domain": top[0]["domain"], "score": top[0]["score"], "epc_cpc": top[0]["epc_cpc"],
                          "breakeven": top[0]["breakeven"], "cost5": top[0]["cost5"], "assumed": top[0]["assumed"]}, indent=2)
    agents = head(f"For Your Agents | {BRAND}", "Machine-readable domain yield data, a JSON schema, llms.txt and MCP tools.", "/for-agents.html") + f"""
<h1>For your agents.</h1>
<p class=sub>Structured data first. No scraping, no HTML parsing.</p>

<section><h2>Read now (no key, static files)</h2><table>
<tr><th>Resource</th><th>URL</th></tr>
<tr><td>Board rows (JSON)</td><td><a href="/data/board.json">{BASE}/data/board.json</a></td></tr>
<tr><td>Full Yield Cards (JSON)</td><td><a href="/data/cards.json">{BASE}/data/cards.json</a></td></tr>
<tr><td>JSON Schema for board rows</td><td><a href="/data/board.schema.json">{BASE}/data/board.schema.json</a></td></tr>
<tr><td>llms.txt</td><td><a href="/llms.txt">{BASE}/llms.txt</a></td></tr>
</table>
<p>Current data is a <b>sample</b> of {len(rows)} names from one scan on 2026-12-15. It is not a live feed.</p></section>

<section><h2>A row, as an agent sees it</h2><pre>{html.escape(example)}</pre>
<p>Fields: <code>score</code> 0-5, <code>epc_cpc</code> (1.25 or more clears the 25% return gate), <code>breakeven</code> payout per conversion, <code>cost5</code> modeled spend to 5 clients, <code>assumed</code> the inputs that were guessed, not measured.</p></section>

<section><h2>Rules for using this data</h2><ul>
<li>Treat every dollar estimate as a model output. Always pass along the <code>assumed</code> list.</li>
<li>Do not present <code>verdict</code> as advice to buy. Gates are keyword heuristics, not legal clearance.</li>
<li>Check availability and trademarks yourself before spending money.</li></ul></section>

<section><h2>MCP tools</h2>
<p>The server runs locally over stdio today. A hosted remote endpoint is <b>not live yet</b>; this page will say so when it is.</p>
<table><tr><th>Tool</th><th>Stage</th><th>Status</th></tr>
<tr><td><code>import_drop_list</code></td><td>find</td><td>live</td></tr>
<tr><td><code>yield_card_for</code>, <code>score_batch</code></td><td>score, estimate yield</td><td>live</td></tr>
<tr><td><code>log_outcome</code>, <code>ledger_summary</code></td><td>log outcomes</td><td>live</td></tr>
<tr><td><code>generate_landing_page</code></td><td>deploy</td><td>partial</td></tr>
<tr><td><code>backorder</code>, <code>deploy_site</code></td><td>backorder, deploy</td><td>stubs, no action taken</td></tr></table>
<p>Agent credits ($49 per 1,000 calls) start when the hosted endpoint ships. <a href="/#pricing">See pricing</a>.</p></section>
{FOOT}"""
    (OUT / "for-agents.html").write_text(agents)

    llms = f"""# {BRAND}

> Domain yield intelligence: a score, break-even payout and modeled monthly yield for each domain, plus a ledger of real outcomes. Current public data is a sample of {len(rows)} names from one scan on 2026-12-15. All dollar figures are modeled from assumed inputs, not measured results.

## Data
- [Board rows (JSON)]({BASE}/data/board.json): ranked rows with score, EPC/CPC, break-even, cost to 5 clients, assumptions.
- [Full Yield Cards (JSON)]({BASE}/data/cards.json): gates with reasons, subscores, scenarios (low/mid/high), provenance.
- [JSON Schema]({BASE}/data/board.schema.json): schema for board rows.

## Pages
- [For Your Agents]({BASE}/for-agents.html): resources, field meanings, MCP tool status.
- [Board]({BASE}/board.html): sortable human view of the same rows.
- [Home and pricing]({BASE}/): what the product does and what it costs.

## Usage notes
- Always report the assumptions listed in each row (`assumed`) alongside any estimate.
- A hosted MCP endpoint is not live yet; the server runs locally over stdio.
- Not affiliated with ExpiredDomains.net, CatchDoms, DataForSEO or NameBio.
"""
    (OUT / "llms.txt").write_text(llms)
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    urls = ["/", "/board.html", "/for-agents.html", "/llms.txt", "/data/board.json", "/data/cards.json", "/data/board.schema.json"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    (OUT / "_headers").write_text("/data/*\n  Access-Control-Allow-Origin: *\n  Content-Type: application/json; charset=utf-8\n\n/llms.txt\n  Content-Type: text/plain; charset=utf-8\n")
    print(f"built {len(rows)} rows ({len(live)} not skipped) -> {OUT}")


if __name__ == "__main__":
    build()
