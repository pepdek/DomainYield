"""MCP server: find -> score -> estimate yield -> backorder -> deploy -> log outcomes.

Run:  python -m domain_yield.server            (stdio)
      DOMAIN_YIELD_DB=/path/ledger.db python -m domain_yield.server
"""
from __future__ import annotations

import html
import json
import os
from typing import Any, Optional

from mcp.server.mcpserver import MCPServer

from .cards import candidate_from_dict, yield_card
from .importer import parse_table
from .ledger import Ledger

server = MCPServer("domain-yield")
_ledger: Optional[Ledger] = None


def ledger() -> Ledger:
    global _ledger
    if _ledger is None:
        _ledger = Ledger()
    return _ledger


@server.tool()
def import_drop_list(text: str) -> dict[str, Any]:
    """FIND: parse a pasted or exported ExpiredDomains-style table (columns like
    Domain, ABY, BL, SG, CPC, COMP, Status) into candidates ready for score_batch."""
    cands = parse_table(text)
    return {"count": len(cands), "candidates": [c.__dict__ for c in cands]}


@server.tool()
def yield_card_for(domain: str, cpc: float, volume_global: float, comp: float = 50.0,
                   type: Optional[str] = None, category: Optional[str] = None,
                   payout: Optional[float] = None, cvr: Optional[float] = None,
                   close_rate: Optional[float] = None, aov: Optional[float] = None,
                   commission: Optional[float] = None, offer_confidence: int = 2,
                   backlinks: int = 0, monthly_ad_budget: Optional[float] = None) -> dict[str, Any]:
    """SCORE + ESTIMATE YIELD: one structured Yield Card (gates with reasons, 0-5
    rubric, break-even economics, low/mid/high scenarios, provenance). Supply real
    payout/cvr when you know them; otherwise priors are used and listed as assumptions."""
    c = candidate_from_dict(dict(domain=domain, cpc=cpc, volume_global=volume_global, comp=comp,
                                 type=type, category=category, payout=payout, cvr=cvr,
                                 close_rate=close_rate, aov=aov, commission=commission,
                                 offer_confidence=offer_confidence, backlinks=backlinks))
    return yield_card(c, ledger=ledger(), monthly_ad_budget=monthly_ad_budget)


@server.tool()
def score_batch(candidates: list[dict[str, Any]], top: int = 10) -> dict[str, Any]:
    """SCORE: rank many candidates (dicts with domain, cpc, volume_global, comp, ...).
    Candidates failing a hard gate are listed separately with the reason."""
    cards = [yield_card(candidate_from_dict(d), ledger=ledger()) for d in candidates]
    ok = sorted([c for c in cards if not c["verdict"].startswith("skip")],
                key=lambda c: -c["composite_score_0_to_5"])
    skipped = [{"domain": c["domain"], "verdict": c["verdict"]} for c in cards if c["verdict"].startswith("skip")]
    return {"ranked": ok[:top], "skipped": skipped, "evaluated": len(cards)}


@server.tool()
def log_outcome(domain: str, spend: float = 0.0, clicks: int = 0, conversions: int = 0,
                revenue: float = 0.0, category: Optional[str] = None, type: Optional[str] = None,
                domain_cost: Optional[float] = None, notes: str = "") -> dict[str, Any]:
    """LOG OUTCOMES: record real spend/clicks/conversions/revenue. This is what
    calibrates future yield estimates for the same category."""
    return ledger().log_outcome(domain, spend=spend, clicks=clicks, conversions=conversions,
                                revenue=revenue, category=category, type=type, cost=domain_cost, notes=notes)


@server.tool()
def ledger_summary(category: Optional[str] = None) -> dict[str, Any]:
    """LEDGER: totals and per-domain results (profit, ROI, CVR, EPC)."""
    return ledger().summary(category)


@server.tool()
def generate_landing_page(domain: str, headline: str, offer_name: str, offer_url: str,
                          bullets: list[str], cta: str = "Get a quote") -> dict[str, Any]:
    """DEPLOY (partial): returns a static one-file landing page. Hosting and DNS are
    NOT automated in v0: upload it to Netlify/Cloudflare Pages and point DNS yourself."""
    esc = html.escape
    lis = "".join(f"<li>{esc(b)}</li>" for b in bullets)
    page = (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{esc(headline)}</title><style>body{{font:18px system-ui;max-width:640px;margin:48px auto;padding:0 20px}}"
            f"a.b{{display:inline-block;background:#111;color:#fff;padding:14px 22px;border-radius:8px;text-decoration:none}}</style>"
            f"<h1>{esc(headline)}</h1><ul>{lis}</ul><p><a class=b href='{esc(offer_url, quote=True)}' rel='sponsored noopener'>{esc(cta)}</a></p>"
            f"<small>{esc(domain)} is an independent site. Offer: {esc(offer_name)}. We may be paid for referrals.</small>")
    return {"domain": domain, "filename": "index.html", "html": page,
            "note": "Add your own privacy policy and ad disclosures before running traffic."}


@server.tool()
def backorder(domain: str) -> dict[str, Any]:
    """BACKORDER (stub): not implemented in v0. Requires registrar/backorder API keys
    (e.g. DropCatch, SnapNames, Dynadot). Returns instructions only; places no order."""
    return {"implemented": False, "domain": domain,
            "next_step": "Place the backorder at your registrar of choice; v0 does not hold credentials or spend money."}


@server.tool()
def deploy_site(domain: str) -> dict[str, Any]:
    """DEPLOY (stub): hosting/DNS automation is not implemented in v0. Use generate_landing_page."""
    return {"implemented": False, "domain": domain,
            "next_step": "Use generate_landing_page, then publish the file to your host and set DNS."}


def main() -> None:
    server.run(transport=os.environ.get("MCP_TRANSPORT", "stdio"))


if __name__ == "__main__":
    main()
