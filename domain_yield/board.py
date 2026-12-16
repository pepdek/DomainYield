"""Yield Board: a ranked, explained list you can browse (the ExpiredDomains hook, pre-scored).

    python -m domain_yield.board drops.tsv -o board.html
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

from .cards import yield_card
from .importer import parse_table
from .ledger import Ledger


def why(card: dict[str, Any]) -> str:
    """One plain-language reason for the verdict, built only from card fields."""
    bad = [g for g in card["gates"] if g["status"] == "fail"]
    if bad:
        return "; ".join(f"{g['gate']}: {g['detail']}" for g in bad)[:220]
    e = card["economics"]
    flags = [g["gate"] for g in card["gates"] if g["status"] == "flag"]
    parts = [f"EPC/CPC {e['epc_to_cpc']}x on assumed inputs",
             f"break-even ${e['breakeven_payout_per_conversion']:.0f}/conversion",
             f"~${e['cost_to_5_clients']:,} to reach 5 clients"]
    if flags:
        parts.append("flags: " + ", ".join(flags))
    return "; ".join(parts)


def build_rows(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for c in cards:
        sc = c["yield"]["scenarios"]
        key = "affiliate" if "affiliate" in sc else "lead_rent"
        e = c["economics"]
        rows.append({
            "domain": c["domain"], "type": c["type"], "score": c["composite_score_0_to_5"],
            "verdict": c["verdict"], "skip": c["verdict"].startswith("skip"),
            "epc_cpc": e["epc_to_cpc"], "breakeven": e["breakeven_payout_per_conversion"],
            "cost5": e["cost_to_5_clients"], "cpc": e["cpc"],
            "low": sc[key]["low"], "mid": sc[key]["mid"], "high": sc[key]["high"],
            "why": why(c), "assumed": ", ".join(c["provenance"]["assumptions"]) or "none",
        })
    rows.sort(key=lambda r: (r["skip"], -r["score"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Yield Board</title>
<style>
body{font:15px system-ui;margin:0;color:#111;background:#fafafa}
header{padding:16px 20px;background:#111;color:#fff}
header h1{margin:0;font-size:20px} header p{margin:4px 0 0;color:#bbb;font-size:13px}
.bar{padding:10px 20px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;background:#fff;border-bottom:1px solid #ddd}
input{padding:6px 8px;border:1px solid #bbb;border-radius:6px}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{padding:7px 10px;border-bottom:1px solid #eee;text-align:left;vertical-align:top;font-size:14px}
th{cursor:pointer;background:#f3f3f3;position:sticky;top:0}
tr.skip{opacity:.5}
.score{font-weight:700} .good{color:#0a7d4f} .meh{color:#8a6d00} .bad{color:#b3261e}
.why{color:#444;font-size:13px;max-width:420px}
.note{padding:10px 20px;background:#fff7e0;border-left:4px solid #c68a00;font-size:13px}
</style>
<header><h1>Yield Board</h1><p>__COUNT__ domains, ranked by score. Browse the top; open "why" to see the reasoning.</p></header>
<div class=note><b>Model output, not measured results.</b> Payout and conversion are assumed priors unless you supplied real ones
(see the Assumed column). Gates are keyword heuristics, not legal clearance. Log outcomes to calibrate.</div>
<div class=bar><input id=q placeholder="filter domains" oninput=render()>
<label><input type=checkbox id=hide checked onchange=render()> hide skipped</label>
<label>min score <input id=min type=number step=0.25 value=0 style="width:70px" oninput=render()></label></div>
<table><thead><tr id=h></tr></thead><tbody id=b></tbody></table>
<script>
const rows = __ROWS__;
const cols=[["rank","#"],["domain","Domain"],["type","Type"],["score","Score"],["verdict","Verdict"],["epc_cpc","EPC/CPC"],
["breakeven","Break-even $/conv"],["cost5","Est. cost to 5 clients"],["mid","Mid $/mo net"],["why","Why"],["assumed","Assumed"]];
let sk="rank",dir=1;
const h=document.getElementById("h");
cols.forEach(([k,l])=>{const t=document.createElement("th");t.textContent=l;t.onclick=()=>{dir=(sk===k)?-dir:1;sk=k;render()};h.appendChild(t)});
function cls(s){return s>=3.5?"good":s>=3?"meh":"bad"}
function render(){
 const q=document.getElementById("q").value.toLowerCase(),hide=document.getElementById("hide").checked,mn=+document.getElementById("min").value||0;
 const r=rows.filter(x=>(!hide||!x.skip)&&x.score>=mn&&x.domain.toLowerCase().includes(q))
  .sort((a,b)=>(a[sk]>b[sk]?1:a[sk]<b[sk]?-1:0)*dir);
 const b=document.getElementById("b");b.textContent="";
 r.forEach(x=>{const tr=document.createElement("tr");if(x.skip)tr.className="skip";
  cols.forEach(([k])=>{const td=document.createElement("td");let v=x[k];
   if(k==="score"){td.className="score "+cls(v)}
   if(k==="why"||k==="assumed")td.className="why";
   if(k==="breakeven")v="$"+v.toFixed(0);if(k==="cost5")v="$"+Number(v).toLocaleString();if(k==="mid")v=(v<0?"-$":"$")+Math.abs(v).toFixed(0);
   td.textContent=v;tr.appendChild(td)});b.appendChild(tr)});
}
render();
</script>
"""


def render(rows: list[dict[str, Any]]) -> str:
    payload = json.dumps(rows).replace("</", "<\\/")
    return PAGE.replace("__ROWS__", payload).replace("__COUNT__", html.escape(str(len(rows))))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render a Yield Board from an ExpiredDomains-style table.")
    ap.add_argument("input", help="TSV/CSV/pasted table file (Domain, ABY, BL, SG, CPC, COMP, Status)")
    ap.add_argument("-o", "--out", default="board.html")
    ap.add_argument("--db", default=None, help="ledger path for calibration (optional)")
    a = ap.parse_args(argv)
    text = Path(a.input).read_text()
    cands = parse_table(text)
    if not cands:
        print("No rows parsed. Expect columns: Domain, ABY, BL, SG, CPC, COMP, Status.", file=sys.stderr)
        return 1
    led = Ledger(a.db) if a.db else None
    cards = [yield_card(c, ledger=led) for c in cands]
    rows = build_rows(cards)
    Path(a.out).write_text(render(rows))
    print(f"{len(rows)} domains -> {a.out}  ({sum(not r['skip'] for r in rows)} not skipped)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
