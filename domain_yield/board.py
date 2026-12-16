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


COLS = [("rank", "#", False), ("domain", "Domain", False), ("score", "Score", True), ("verdict", "Verdict", False),
        ("epc_cpc", "EPC/CPC", True), ("breakeven", "Break-even", True),
        ("cost5", "Cost to 5", True), ("mid", "Mid / mo", True)]


def _cls(score: float) -> str:
    return "good" if score >= 3.5 else ("" if score >= 3 else "bad")


def rows_html(rows: list[dict[str, Any]]) -> str:
    """Server-rendered rows, so crawlers and agents that do not run JavaScript see the data."""
    out = []
    for r in rows:
        mid = ("-$" if r["mid"] < 0 else "$") + f"{abs(r['mid']):,.0f}"
        out.append(
            f"<tr{' class=skip' if r['skip'] else ''}><td>{r['rank']}</td>"
            f"<td><span class=dom>{html.escape(r['domain'])}</span> <span class=tag>{html.escape(r['type'])}</span>"
            f"<span class=sub>{html.escape(r['why'])}</span><span class=sub>Assumed: {html.escape(r['assumed'])}</span></td>"
            f"<td class=num><span class='big {_cls(r['score'])}'>{r['score']}</span></td>"
            f"<td>{html.escape(r['verdict'])}</td><td class=num>{r['epc_cpc']}x</td>"
            f"<td class=num>${r['breakeven']:,.0f}</td><td class=num>${r['cost5']:,.0f}</td>"
            f"<td class=num><span class=big>{mid}</span></td></tr>")
    return "".join(out)


def table_html(rows: list[dict[str, Any]]) -> str:
    th = "".join(
        f"<th scope=col{' class=num' if num else ''} data-k={k} aria-sort=none tabindex=0>{label}</th>" for k, label, num in COLS)
    return (f"<div class=tablewrap role=region aria-label='Yield board table' tabindex=0><table id=board>"
            f"<caption>{len(rows)} domains ranked by score. Click a column to sort.</caption>"
            f"<thead><tr>{th}</tr></thead><tbody id=b>{rows_html(rows)}</tbody></table></div>")


CONTROLS = """<div class=bar><label>Filter <input type=search id=q placeholder="domain"></label>
<label><input type=checkbox id=hide checked> hide skipped</label>
<label>Min score <input id=min type=number step=0.25 value=0 style="width:80px"></label></div>"""

SCRIPT = """<script>
(function(){
const rows=__ROWS__;let sk="rank",dir=1;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cls=s=>s>=3.5?"good":s>=3?"":"bad";
function render(){
 const q=document.getElementById("q").value.toLowerCase(),hide=document.getElementById("hide").checked,mn=+document.getElementById("min").value||0;
 const r=rows.filter(x=>(!hide||!x.skip)&&x.score>=mn&&x.domain.toLowerCase().includes(q))
  .sort((a,b)=>(a[sk]>b[sk]?1:a[sk]<b[sk]?-1:0)*dir);
 document.getElementById("b").innerHTML=r.map(x=>{const mid=(x.mid<0?"-$":"$")+Math.abs(x.mid).toLocaleString(undefined,{maximumFractionDigits:0});
  return "<tr"+(x.skip?" class=skip":"")+"><td>"+x.rank+"</td><td><span class=dom>"+esc(x.domain)+"</span> <span class=tag>"+esc(x.type)+"</span>"+
  "<span class=sub>"+esc(x.why)+"</span><span class=sub>Assumed: "+esc(x.assumed)+"</span></td>"+
  "<td class=num><span class='big "+cls(x.score)+"'>"+x.score+"</span></td><td>"+esc(x.verdict)+"</td><td class=num>"+x.epc_cpc+"x</td>"+
  "<td class=num>$"+Math.round(x.breakeven).toLocaleString()+"</td><td class=num>$"+Number(x.cost5).toLocaleString()+"</td><td class=num><span class=big>"+mid+"</span></td></tr>"}).join("");
 document.querySelectorAll("#board th").forEach(t=>t.setAttribute("aria-sort",t.dataset.k===sk?(dir>0?"ascending":"descending"):"none"));
}
function sortBy(k){dir=(sk===k)?-dir:1;sk=k;render()}
document.querySelectorAll("#board th").forEach(t=>{t.onclick=()=>sortBy(t.dataset.k);t.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();sortBy(t.dataset.k)}}});
["q","hide","min"].forEach(id=>document.getElementById(id).addEventListener("input",render));
})();
</script>"""

NOTE = ("Model output, not measured results. Payout and conversion are assumed priors unless you supplied real ones "
        "(see Assumed under each domain). Gates are keyword heuristics, not legal clearance. Log outcomes to calibrate.")


def board_body(rows: list[dict[str, Any]]) -> str:
    payload = json.dumps(rows).replace("</", "<\\/")
    return (f"<div class=note>{html.escape(NOTE)}</div>{CONTROLS}{table_html(rows)}"
            + SCRIPT.replace("__ROWS__", payload))


def render(rows: list[dict[str, Any]]) -> str:
    """Standalone page for the CLI. The website builds its own page around board_body()."""
    from .theme import CSS
    return (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Yield Board</title><style>{CSS}</style><div class=wrap><h1 style='margin-top:40px;font-size:36px'>Yield Board</h1>"
            f"<p class=lede>{len(rows)} domains, ranked by score.</p>{board_body(rows)}</div></html>")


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
