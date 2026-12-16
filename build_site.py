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
from domain_yield.board import build_rows
from domain_yield.cards import candidate_from_dict, yield_card
from domain_yield import data as ydata

BRAND = "DomainDelver"
BASE = os.environ.get("BASE_URL", "https://domain-yield-board.netlify.app").rstrip("/")
OUT = Path(os.environ.get("OUT_DIR") or Path(__file__).parent / "site")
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

from domain_yield.board import board_body
from domain_yield.theme import CSS

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' "
           "fill='%23EEEFED'/%3E%3Cpath d='M9 7h7a9 9 0 0 1 0 18H9z' fill='none' stroke='%23165E83' stroke-width='3'/%3E%3C/svg%3E")
NAV = [("/board.html", "Board"), ("/for-agents.html", "For Your Agents"), ("/methodology.html", "Methodology"), ("/#pricing", "Pricing")]
TAGLINE = "Know what a domain earns before you buy it."


def jsonld(*objs):
    return "".join('<script type="application/ld+json">' + json.dumps(o, separators=(",", ":")).replace("</", "<\\/") + "</script>" for o in objs)


def org():
    return {"@context": "https://schema.org", "@type": "Organization", "@id": f"{BASE}/#org", "name": BRAND, "url": BASE + "/",
            "description": "Yield estimates, break-even math and an outcome ledger for domains, for people and agents."}


def crumbs(name, path):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": BRAND, "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": name, "item": BASE + path}]}


def head(title, desc, path, ld="", noindex=False, wide=False):
    assert len(title) <= 60 and len(desc) <= 160, (title, len(title), len(desc))
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == path else ""}>{n}</a>' for h, n in NAV)
    robots = "noindex,follow" if noindex else "index,follow,max-image-preview:large,max-snippet:-1"
    e = html.escape
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name=description content="{e(desc)}"><meta name=robots content="{robots}">
<meta name=theme-color content="#EEEFED"><link rel=icon href="{FAVICON}">
<link rel=canonical href="{BASE}{path}">
<link rel=alternate type="application/json" href="{BASE}/data/board.json" title="Yield board (JSON)">
<link rel=alternate type="text/plain" href="{BASE}/llms.txt" title="llms.txt">
<meta property=og:type content=website><meta property=og:site_name content="{BRAND}"><meta property=og:url content="{BASE}{path}">
<meta property=og:title content="{e(title)}"><meta property=og:description content="{e(desc)}">
<meta property=og:image content="{BASE}/og.png"><meta property=og:image:width content=1200><meta property=og:image:height content=630>
<meta name=twitter:card content=summary_large_image><meta name=twitter:title content="{e(title)}"><meta name=twitter:description content="{e(desc)}">
<style>{CSS}</style>{ld}</head><body><a class=skip-link href="#main">Skip to content</a>
<header class=site><div class="wrap{' wide' if wide else ''}"><nav aria-label=Primary><a class=brand href="/">{BRAND}</a><span class=links>{links}</span></nav></div></header>
<main id=main class="wrap{' wide' if wide else ''}">"""


def foot():
    links = "".join(f'<a href="{h}">{n}</a>' for h, n in [("/", "Home"), ("/board.html", "Board"), ("/for-agents.html", "For Your Agents"),
                                                           ("/methodology.html", "Methodology"), ("/llms.txt", "llms.txt"),
                                                           ("/data/board.json", "Data (JSON)")])
    return (f"</main><footer><div class=wrap><div class=flinks>{links}</div><p>{html.escape(DISCLAIMER)}</p>"
            f"<p>{BRAND} is independent and not affiliated with ExpiredDomains.net, CatchDoms, DataForSEO or NameBio. "
            f"Last updated {TODAY}.</p></div></footer></body></html>")


def agent_prompt():
    return f"""You are helping me evaluate domain names using {BRAND} ({BASE}). Follow these steps.

DATA (static JSON, no key, CORS open; updated {TODAY}):
- Board rows: {BASE}/data/board.json
- Full cards: {BASE}/data/cards.json
- JSON Schema: {BASE}/data/board.schema.json
- Formulas and assumptions: {BASE}/methodology.html
The data is a SAMPLE of 10 names from one scan on 2026-12-15, not a live feed. Every dollar figure is modeled, not measured.

STEPS
1. Fetch board.json. Validate it against board.schema.json if you can. If a fetch fails, say so and stop; do not invent rows.
2. Take rows where skip is false. Rank by score (0-5). Show for each: domain, score, epc_cpc, breakeven, cost5, verdict.
3. For every row you present, state its "assumed" list (the inputs that were guessed, such as payout, cvr, close, us_share). Never drop it.
4. Ask me for my real payout per lead (or order value and commission) and my real CPC. Recompute: EPC = payout x conversion rate; I need EPC >= 1.25 x CPC for a 25% return; break-even payout = 1.25 x CPC / conversion rate. Show the math.
5. Recommend at most 3 names to TEST (a small paid-traffic test, about $300), not to buy outright. Say what result would make me kill the test and what would make me scale it.
6. Before I spend money, tell me to check: the domain is still available, trademark clearance, and that the offer I plan to send traffic to is approved.

RULES
- Verdicts and scores are model output, not advice to buy. Gates are keyword heuristics, not legal clearance.
- A high score that rests on an assumed payout is a prior artifact. Say so when the assumed list includes payout.
- Do not claim a hosted MCP endpoint exists. It is not live yet; an MCP server runs locally over stdio only.
- Do not present estimates as guaranteed earnings. Do not give investment advice.
- Report outcomes honestly. If I log real results later, they replace the assumptions.
"""


def og_image():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    f = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
    try:
        big, small, brand = ImageFont.truetype(f, 72), ImageFont.truetype(f, 30), ImageFont.truetype(f, 34)
    except OSError:
        big = small = brand = ImageFont.load_default()
    im = Image.new("RGB", (1200, 630), "#EEEFED")
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, 1160, 590], outline="#BDC0BA", width=2)
    d.text((90, 90), BRAND, font=brand, fill="#165E83")
    d.text((90, 200), "Know what a domain\nearns before you buy it.", font=big, fill="#23262A", spacing=14)
    d.text((90, 500), "Yield estimates, break-even math, outcome ledger.", font=small, fill="#5B6068")
    im.save(OUT / "og.png", optimize=False)


def build():
    cards = [yield_card(candidate_from_dict(d)) for d in SHORTLIST]
    rows = build_rows(cards)
    OUT.mkdir(parents=True, exist_ok=True)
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
    best_epc = max(r["epc_cpc"] for r in live)
    e = html.escape

    def sample_rows():
        return "".join(
            f"<tr><td><span class=dom>{e(r['domain'])}</span><span class=sub>{e(r['verdict'])}</span></td>"
            f"<td class=num><span class='big {'good' if r['score'] >= 3.5 else ''}'>{r['score']}</span></td>"
            f"<td class=num>{r['epc_cpc']}x</td><td class=num>${r['breakeven']:.0f}</td><td class=num>${r['cost5']:,}</td></tr>"
            for r in top)

    stages = [("Find", "Paste or import an ExpiredDomains-style list", "live", "import_drop_list"),
              ("Score", "Hard gates plus a 0-5 rubric", "live", "score_batch"),
              ("Estimate yield", "Low, mid and high per use, with assumptions listed", "live", "yield_card_for"),
              ("Backorder", "Place the order at your registrar", "not built", "stub only"),
              ("Deploy", "Static landing page generator; no hosting automation", "partial", "generate_landing_page"),
              ("Log outcomes", "Spend, clicks, conversions, revenue per domain", "live", "log_outcome")]
    stage_rows = "".join(
        f"<tr><td><span class=dom style='font-size:16px'>{s}</span></td><td>{d}</td>"
        f"<td><span class='tag {'live' if st == 'live' else ''}'>{st}</span></td><td><code>{t}</code></td></tr>" for s, d, st, t in stages)

    faq = [("What is domain yield intelligence?",
            "It is estimating what a domain can earn before you buy it: lead rental, affiliate, parking or a flip, with the break-even payout and a ledger of real results that calibrates the estimates over time."),
           ("Is the data live?",
            f"No. The public data is a sample of {len(rows)} names from one scan on 2026-12-15. Live drop, backlink and keyword feeds are next."),
           ("Where do the dollar figures come from?",
            "They are modeled from assumed payout, conversion rate and US share of search volume. Every row lists the assumptions it used. Logged outcomes replace the assumptions as they accumulate."),
           ("Does DomainDelver tell me what to buy?",
            "No. Scores and verdicts are model output. Gates are keyword heuristics, not trademark or legal clearance. Check availability and trademarks yourself."),
           ("Can an agent use it?",
            "Yes. The data is static JSON with a schema, and an MCP server runs locally over stdio. A hosted endpoint is not live yet. See For Your Agents.")]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    web_ld = {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{BASE}/#site", "name": BRAND, "url": BASE + "/",
              "publisher": {"@id": f"{BASE}/#org"}}

    index = head(f"{BRAND}: know what a domain earns before you buy", "Yield estimates, break-even payout and an outcome ledger for every domain. Data and MCP tools for people and agents.",
                 "/", jsonld(org(), web_ld, faq_ld)) + f"""
<p class=eyebrow style="margin-top:72px">Domain yield intelligence</p>
<h1 style="margin-top:0">{TAGLINE}</h1>
<p class=lede>{BRAND} gives every domain a score, the payout per lead it needs to hit a 25% return, and a ledger of real outcomes. Built for people and for agents.</p>
<a class="btn primary" href="#pricing">Get the Board</a><a class=btn href="/for-agents.html">For your agents</a>

<section aria-labelledby=sample><h2 id=sample>Sample: top {len(top)} of {len(rows)} names</h2>
<p class=meta>Scan of 2026-12-15. Modeled, not measured.</p>
<div class=stats>
<div class=stat><span class=n>{len(rows)}</span><span class=l>Names scored</span></div>
<div class=stat><span class=n>{len(live)}</span><span class=l>Pass the gates</span></div>
<div class=stat><span class=n>{top[0]['score']}</span><span class=l>Top score of 5</span></div>
<div class=stat><span class=n>{best_epc}x</span><span class=l>Best EPC/CPC</span></div></div>
<p style="height:20px;margin:0"></p>
<div class=tablewrap role=region aria-label="Top sample names" tabindex=0><table>
<caption>EPC/CPC of 1.25x or more clears the 25% return gate.</caption>
<thead><tr><th scope=col>Domain</th><th scope=col class=num>Score</th><th scope=col class=num>EPC/CPC</th><th scope=col class=num>Break-even per lead</th><th scope=col class=num>Cost to 5 clients</th></tr></thead>
<tbody>{sample_rows()}</tbody></table></div>
<div class=note>{e(DISCLAIMER)}</div>
<p><a href="/board.html">Open the full sortable board</a> &middot; <a href="/data/board.json">Data (JSON)</a> &middot; <a href="/methodology.html">How scores work</a></p></section>

<section aria-labelledby=works><h2 id=works>What works today</h2>
<div class=tablewrap role=region aria-label="Feature status" tabindex=0><table>
<thead><tr><th scope=col>Stage</th><th scope=col>What it does</th><th scope=col>Status</th><th scope=col>Tool</th></tr></thead><tbody>{stage_rows}</tbody></table></div>
<p style="margin-top:16px">Live drop, backlink and keyword feeds are next. Today you supply CPC, volume and COMP from your own list.</p></section>

<section id=pricing aria-labelledby=price-h><h2 id=price-h>Pricing</h2><p class=meta>Launch pricing, subject to change. No free plan beyond the sample above.</p>
<div class=grid>
<div class=card><h3>Preview</h3><div class=price>$0</div><p>The sample board and JSON you see here. A free daily top 3 follows with live data.</p></div>
<div class=card><h3>Board</h3><div class=price>$1<small> first month</small></div><p><b>Then $9/mo or $99/yr.</b> The daily list of 10-15 picks, a yield card for each, and alerts when a pick is about to close.</p><p class=meta>Not live yet. Opens when live data ships.</p><a class="btn primary off" id=buy-board href="#pricing">Opens soon</a><a class="btn off" id=buy-board-year href="#pricing">Annual, $99</a></div>
<div class=card><h3>Agents</h3><div class=price>$49<small> /1,000 calls</small></div><p>API and MCP credits, separate from the Board. No seat fee.</p><p class=meta>Starts when the hosted endpoint ships.</p><a class="btn primary off" id=buy-agents href="#pricing">Opens soon</a></div>
</div>
<p class=meta style="margin-top:16px">Checkout is run by Lemon Squeezy. Paid tiers open when the store is connected; until then the buttons stay off rather than going nowhere.</p></section>

<section aria-labelledby=faq-h><h2 id=faq-h>Questions</h2>{faq_html}</section>
{foot().replace('</main>', '</main>', 1)}""".replace("</body></html>", """<script src="/config.js"></script><script>
(function(){var c=window.DELVER_OPEN?(window.DELVER_CHECKOUT||{}):{};[["buy-board","board","Start for $1"],["buy-board-year","boardYear","Annual, $99"],["buy-agents","agents","Get credits"]].forEach(function(p){
var a=document.getElementById(p[0]);if(a&&c[p[1]]){a.href=c[p[1]];a.className=a.className.replace(" off","");a.textContent=p[2]}})})();
</script></body></html>""")
    (OUT / "index.html").write_text(index)
    (OUT / "config.js").write_text(
        "// Stripe Payment Links (Tacoma Labs). Buttons stay off until OPEN is true, i.e. until the daily list and endpoint exist.\n"
        "window.DELVER_OPEN = false;\n"
        "window.DELVER_CHECKOUT = { board: \"https://buy.stripe.com/dRm6oH1ln9goeKE9FK9Zm0j\", "
        "boardYear: \"https://buy.stripe.com/aFa8wPd452S0auo5pu9Zm0k\", agents: \"https://buy.stripe.com/bJecN59RTcsA9qk2di9Zm0l\" };\n")

    board_ld = [org(), crumbs("Board", "/board.html")]
    board = head(f"Yield Board: {len(rows)} domains ranked | {BRAND}", f"Sortable board of {len(rows)} domains with score, EPC/CPC, break-even payout and modeled monthly yield. Sample data, updated {TODAY}.",
                 "/board.html", jsonld(*board_ld), wide=True) + f"""
<h1 style="font-size:clamp(30px,5vw,44px);margin-top:56px">Yield Board</h1>
<p class=lede>{len(rows)} domains ranked by score. Sample from the 2026-12-15 scan; <a href="/data/board.json">the same rows as JSON</a>.</p>
{board_body(rows)}
{foot()}"""
    (OUT / "board.html").write_text(board)

    example = json.dumps({"domain": top[0]["domain"], "score": top[0]["score"], "epc_cpc": top[0]["epc_cpc"],
                          "breakeven": top[0]["breakeven"], "cost5": top[0]["cost5"], "assumed": top[0]["assumed"]}, indent=2)
    dataset_ld = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{BRAND} yield board sample",
                  "description": f"Scores, EPC/CPC, break-even payout and modeled monthly yield for {len(rows)} domains from one scan on 2026-12-15. Modeled from assumed inputs; not measured results.",
                  "url": BASE + "/for-agents.html", "dateModified": TODAY, "isAccessibleForFree": True,
                  "creator": {"@id": f"{BASE}/#org"},
                  "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/data/board.json"},
                                   {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/data/cards.json"}]}
    agents = head(f"For Your Agents: JSON, schema, llms.txt | {BRAND}", "Machine-readable domain yield data, a JSON schema, llms.txt and MCP tools. Static files, no key.",
                  "/for-agents.html", jsonld(org(), crumbs("For Your Agents", "/for-agents.html"), dataset_ld)) + f"""
<h1 style="margin-top:56px">For your agents.</h1>
<p class=lede>Structured data first. No scraping, no HTML parsing.</p>

<section aria-labelledby=read><h2 id=read>Read now (no key, static files)</h2>
<div class=tablewrap role=region aria-label="Data resources" tabindex=0><table><thead><tr><th scope=col>Resource</th><th scope=col>URL</th></tr></thead><tbody>
<tr><td>Board rows (JSON)</td><td><a href="/data/board.json">{BASE}/data/board.json</a></td></tr>
<tr><td>Full Yield Cards (JSON)</td><td><a href="/data/cards.json">{BASE}/data/cards.json</a></td></tr>
<tr><td>JSON Schema for board rows</td><td><a href="/data/board.schema.json">{BASE}/data/board.schema.json</a></td></tr>
<tr><td>llms.txt</td><td><a href="/llms.txt">{BASE}/llms.txt</a></td></tr></tbody></table></div>
<p style="margin-top:16px">Current data is a <b>sample</b> of {len(rows)} names from one scan on 2026-12-15. It is not a live feed. Updated {TODAY}.</p></section>

<section aria-labelledby=row><h2 id=row>A row, as an agent sees it</h2><pre>{e(example)}</pre>
<p>Fields: <code>score</code> 0-5, <code>epc_cpc</code> (1.25 or more clears the 25% return gate), <code>breakeven</code> payout per conversion, <code>cost5</code> modeled spend to 5 clients, <code>assumed</code> the inputs that were guessed, not measured. See <a href="/methodology.html">Methodology</a>.</p></section>

<section aria-labelledby=rules><h2 id=rules>Rules for using this data</h2><ul class=plain>
<li>Treat every dollar estimate as a model output. Always pass along the <code>assumed</code> list.</li>
<li>Do not present <code>verdict</code> as advice to buy. Gates are keyword heuristics, not legal clearance.</li>
<li>Check availability and trademarks yourself before spending money.</li></ul></section>

<section aria-labelledby=prompt><h2 id=prompt>Starter prompt for your agent</h2>
<p>Paste this into any agent that can fetch URLs. It works today with the static files above. Also available as <a href="/agent-prompt.txt">plain text</a>.</p>
<button class=btn type=button id=copy-prompt>Copy prompt</button><span class=meta id=copy-msg role=status></span>
<pre id=agent-prompt>{e(agent_prompt())}</pre></section>

<section aria-labelledby=mcp><h2 id=mcp>MCP tools</h2>
<p>The server runs locally over stdio today. A hosted remote endpoint is <b>not live yet</b>; this page will say so when it is.</p>
<div class=tablewrap role=region aria-label="MCP tools" tabindex=0><table><thead><tr><th scope=col>Tool</th><th scope=col>Stage</th><th scope=col>Status</th></tr></thead><tbody>
<tr><td><code>import_drop_list</code></td><td>find</td><td><span class="tag live">live</span></td></tr>
<tr><td><code>yield_card_for</code>, <code>score_batch</code></td><td>score, estimate yield</td><td><span class="tag live">live</span></td></tr>
<tr><td><code>log_outcome</code>, <code>ledger_summary</code></td><td>log outcomes</td><td><span class="tag live">live</span></td></tr>
<tr><td><code>generate_landing_page</code></td><td>deploy</td><td><span class=tag>partial</span></td></tr>
<tr><td><code>backorder</code>, <code>deploy_site</code></td><td>backorder, deploy</td><td><span class=tag>stubs, no action taken</span></td></tr></tbody></table></div>
<p style="margin-top:16px">Agent credits ($49 per 1,000 calls) start when the hosted endpoint ships. <a href="/#pricing">See pricing</a>.</p></section>
{foot()}"""
    agents = agents.replace("</body></html>", """<script>(function(){var b=document.getElementById("copy-prompt"),m=document.getElementById("copy-msg"),t=document.getElementById("agent-prompt");
if(!b||!t)return;b.addEventListener("click",function(){var x=t.textContent;function ok(){m.textContent=" Copied."}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(x).then(ok,function(){m.textContent=" Select the text and copy it."})}
else{var r=document.createRange();r.selectNodeContents(t);var s=getSelection();s.removeAllRanges();s.addRange(r);m.textContent=" Press copy."}})})();</script></body></html>""")
    (OUT / "for-agents.html").write_text(agents)
    (OUT / "agent-prompt.txt").write_text(agent_prompt())

    W, P, D = ydata.WEIGHTS, ydata.PRIORS, ydata.DEFAULTS
    wrows = "".join(f"<tr><td>{k}</td><td class=num>{int(v * 100)}%</td></tr>" for k, v in W.items())
    meth = head(f"Methodology: how {BRAND} scores domains", "The gates, the 0-5 rubric weights, the assumed priors and the break-even formulas behind every score. Nothing hidden.",
                "/methodology.html", jsonld(org(), crumbs("Methodology", "/methodology.html"))) + f"""
<h1 style="margin-top:56px">Methodology.</h1>
<p class=lede>How a name becomes a score. Model version <code>{ydata.MODEL_VERSION}</code>, updated {TODAY}.</p>

<section aria-labelledby=econ><h2 id=econ>The break-even math</h2>
<ul class=plain>
<li><b>EPC</b> (earnings per click) = payout x conversion rate for lead gen, or order value x commission x conversion rate for ecommerce.</li>
<li>A {int(D['target_roi'] * 100)}% return needs EPC of at least {1 + D['target_roi']:.2f} x CPC.</li>
<li><b>Break-even payout</b> per conversion = {1 + D['target_roi']:.2f} x CPC / conversion rate.</li>
<li><b>Clicks to 5 clients</b> = 5 / (conversion rate x close rate).</li>
<li><b>Budget gate:</b> a first test of ${D['test_budget']:.0f} must buy {D['min_clicks']} clicks, so CPC must be at most ${D['test_budget'] / D['min_clicks']:.2f}, with a flag band up to 15% over.</li></ul></section>

<section aria-labelledby=gates><h2 id=gates>Hard gates</h2>
<p>A name that fails a gate is skipped, whatever its score: <code>test_budget</code>, <code>trademark</code>, <code>restricted_category</code>, <code>us_market_fit</code>, <code>tld_length</code>, <code>name_quality</code>. Gates are keyword heuristics, not legal clearance.</p></section>

<section aria-labelledby=rubric><h2 id=rubric>The 0-5 rubric</h2>
<div class=tablewrap style="max-width:360px"><table><thead><tr><th scope=col>Factor</th><th scope=col class=num>Weight</th></tr></thead><tbody>{wrows}</tbody></table></div></section>

<section aria-labelledby=priors><h2 id=priors>Assumed priors (not measured)</h2>
<ul class=plain>
<li><b>Lead gen:</b> ${P['lead']['payout']:.0f} payout, {P['lead']['cvr'] * 100:.0f}% conversion, {P['lead']['close'] * 100:.0f}% close.</li>
<li><b>B2B:</b> ${P['b2b']['payout']:.0f} payout, {P['b2b']['cvr'] * 100:.0f}% conversion, {P['b2b']['close'] * 100:.0f}% close.</li>
<li><b>Ecommerce:</b> ${P['ecom']['aov']:.0f} order value, {P['ecom']['commission'] * 100:.0f}% commission, {P['ecom']['cvr'] * 100:.1f}% conversion.</li>
<li><b>US share of global search volume:</b> {int(D['us_share'] * 100)}% unless set per name. A rule of thumb, not a standard.</li></ul>
<p>These are placeholders. A high score that rests on an assumed payout is a prior artifact, not evidence. Each row's <code>assumed</code> field lists what was guessed.</p></section>

<section aria-labelledby=ledger><h2 id=ledger>The ledger</h2>
<p>Log spend, clicks, conversions and revenue per domain. Once a category has 3 or more domains and 150 or more clicks, observed conversion and payout are blended into the priors, weighted by sample size, so estimates move toward what actually happened.</p></section>
{foot()}"""
    (OUT / "methodology.html").write_text(meth)

    nf = head("Page not found | " + BRAND, "That page does not exist. Go to the home page, the board or the data files.", "/404.html", noindex=True) + f"""
<h1 style="margin-top:56px">Not found.</h1><p class=lede>That page does not exist. Try the <a href="/">home page</a>, the <a href="/board.html">board</a> or <a href="/for-agents.html">the data files</a>.</p>{foot()}"""
    (OUT / "404.html").write_text(nf)
    og_image()

    llms = f"""# {BRAND}

> Domain yield intelligence: a score, break-even payout and modeled monthly yield for each domain, plus a ledger of real outcomes. Current public data is a sample of {len(rows)} names from one scan on 2026-12-15. All dollar figures are modeled from assumed inputs, not measured results. Updated {TODAY}.

## Data
- [Board rows (JSON)]({BASE}/data/board.json): ranked rows with score, EPC/CPC, break-even, cost to 5 clients, assumptions.
- [Full Yield Cards (JSON)]({BASE}/data/cards.json): gates with reasons, subscores, scenarios (low/mid/high), provenance.
- [JSON Schema]({BASE}/data/board.schema.json): schema for board rows.

## Pages
- [For Your Agents]({BASE}/for-agents.html): resources, field meanings, MCP tool status.
- [Agent starter prompt]({BASE}/agent-prompt.txt): copy-paste instructions for using the data correctly.
- [Methodology]({BASE}/methodology.html): gates, rubric weights, assumed priors and break-even formulas.
- [Board]({BASE}/board.html): sortable human view of the same rows.
- [Home and pricing]({BASE}/): what the product does and what it costs.

## Usage notes
- Always report the assumptions listed in each row (`assumed`) alongside any estimate.
- A hosted MCP endpoint is not live yet; the server runs locally over stdio.
- Not affiliated with ExpiredDomains.net, CatchDoms, DataForSEO or NameBio.
"""
    (OUT / "llms.txt").write_text(llms)
    bots = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot", "Claude-User", "ClaudeBot",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended"]
    rb = "User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
    rb += "User-agent: Bytespider\nDisallow: /\n\n" + f"Sitemap: {BASE}/sitemap.xml\n"
    (OUT / "robots.txt").write_text(rb)
    urls = ["/", "/board.html", "/for-agents.html", "/methodology.html"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    (OUT / "_headers").write_text(
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n\n"
        "/data/*\n  Access-Control-Allow-Origin: *\n  Content-Type: application/json; charset=utf-8\n  Cache-Control: public, max-age=3600\n\n"
        "/agent-prompt.txt\n  Content-Type: text/plain; charset=utf-8\n  Cache-Control: public, max-age=3600\n\n/llms.txt\n  Content-Type: text/plain; charset=utf-8\n  Cache-Control: public, max-age=3600\n\n"
        "/og.png\n  Cache-Control: public, max-age=86400\n")
    print(f"built {len(rows)} rows ({len(live)} not skipped) -> {OUT}")


if __name__ == "__main__":
    build()
