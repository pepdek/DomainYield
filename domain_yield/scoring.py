"""Gates and rubric scoring.

Every number returned here is derived from explicit inputs plus listed
assumptions. Nothing is "measured" until the ledger calibrates it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

from . import data


@dataclass
class Candidate:
    domain: str
    cpc: float
    volume_global: float
    comp: float = 50.0
    age_year: Optional[int] = None
    backlinks: int = 0
    type: Optional[str] = None          # lead | b2b | ecom (inferred if None)
    category: Optional[str] = None      # niche label used for ledger calibration
    payout: Optional[float] = None      # $ per lead (lead/b2b)
    cvr: Optional[float] = None         # click -> conversion
    close_rate: Optional[float] = None  # lead -> closed client at the buyer
    aov: Optional[float] = None         # ecom average order value
    commission: Optional[float] = None  # ecom commission share
    offer_confidence: int = 2           # 0-5: how real is the offer/buyer price
    us_share: Optional[float] = None
    big_brand_serp: bool = False
    status: str = "unknown"
    notes: str = ""


def split_domain(domain: str) -> tuple[str, str]:
    d = domain.strip()
    label, _, tld = d.rpartition(".")
    return (label or d), tld.lower()


def tokens(label: str) -> list[str]:
    parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", label)
    return [p.lower() for p in parts] or [label.lower()]


def _hits(terms, toks: list[str], joined: str) -> list[str]:
    found = []
    for t in terms:
        t = t.lower()
        if len(t) <= 4:
            if t in toks:
                found.append(t)
        elif t in joined:
            found.append(t)
    return found


def infer_type(label: str) -> str:
    toks = set(tokens(label))
    s = len(toks & data.SERVICE_WORDS)
    p = len(toks & data.PRODUCT_WORDS)
    b = len(toks & data.B2B_WORDS)
    if b and b >= max(s, p):
        return "b2b"
    if p > s:
        return "ecom"
    return "lead"


def gates(c: Candidate, s: dict[str, Any]) -> list[dict[str, str]]:
    label, tld = split_domain(c.domain)
    toks = tokens(label)
    joined = label.lower()
    out: list[dict[str, str]] = []

    max_cpc = s["test_budget"] / s["min_clicks"]
    if c.cpc <= max_cpc:
        st = "pass"
    elif c.cpc <= max_cpc * 1.15:
        st = "flag"
    else:
        st = "fail"
    out.append({
        "gate": "test_budget",
        "status": st,
        "detail": f"CPC ${c.cpc:.2f} vs max ${max_cpc:.2f} "
                  f"(${s['test_budget']:.0f} budget / {s['min_clicks']} clicks)",
    })

    brand = _hits(data.BRAND_TERMS, toks, joined)
    out.append({
        "gate": "trademark",
        "status": "fail" if brand else "pass",
        "detail": (f"Possible brand term(s): {', '.join(brand)}. Run a USPTO search before any spend."
                   if brand else "No brand term matched (heuristic only; not a legal clearance)."),
    })

    restricted = []
    for cat, (terms, note) in data.RESTRICTED.items():
        h = _hits(terms, toks, joined)
        if h:
            restricted.append((cat, h, note))
    out.append({
        "gate": "restricted_category",
        "status": "fail" if restricted else "pass",
        "detail": ("; ".join(f"{cat} ({', '.join(h)}): {note}" for cat, h, note in restricted)
                   if restricted else "No restricted-category term matched."),
    })

    geo = [g for g in data.FOREIGN_GEO if (len(g) <= 4 and g in toks) or (len(g) > 4 and g in joined)]
    out.append({
        "gate": "us_market_fit",
        "status": "fail" if geo else "pass",
        "detail": (f"Foreign-market term(s): {', '.join(geo)}" if geo else "No foreign-market term matched."),
    })

    out.append({
        "gate": "tld_length",
        "status": "pass" if (tld == "com" and len(label) <= 16) else "flag",
        "detail": f".{tld}, {len(label)} chars",
    })

    typos = [f"{k} -> {v}" for k, v in data.TYPO_MAP.items() if k in joined]
    triple = re.search(r"(.)\1\1", joined)
    if typos or triple:
        out.append({
            "gate": "name_quality",
            "status": "flag",
            "detail": "Likely typo/odd spelling: " + (", ".join(typos) or "repeated letters"),
        })
    else:
        out.append({"gate": "name_quality", "status": "pass", "detail": "No known typo pattern."})
    return out


def resolve(c: Candidate, s: dict[str, Any], calib: Optional[dict] = None) -> dict[str, Any]:
    """Effective model parameters, with the list of values that are assumptions."""
    label, _ = split_domain(c.domain)
    typ = c.type or infer_type(label)
    pri = data.PRIORS[typ]
    assumed: list[str] = []
    if c.type is None:
        assumed.append("type (inferred from name)")

    def pick(val, key):
        if val is not None:
            return val
        assumed.append(key)
        return pri[key]

    cvr = pick(c.cvr, "cvr")
    if typ == "ecom":
        aov = pick(c.aov, "aov")
        comm = pick(c.commission, "commission")
        payout = aov * comm
        close = 1.0
    else:
        payout = pick(c.payout, "payout")
        close = pick(c.close_rate, "close")
    us_share = c.us_share if c.us_share is not None else s["us_share"]
    if c.us_share is None:
        assumed.append("us_share")

    calibrated, n = False, 0
    if calib and calib.get("n_domains", 0) >= 3 and calib.get("clicks", 0) >= 150:
        n = calib["n_domains"]
        w = n / (n + 5.0)
        conv = calib["conversions"]
        obs_cvr = conv / calib["clicks"]
        if c.cvr is None:
            cvr = w * obs_cvr + (1 - w) * cvr
        if conv > 0 and (c.payout is None and c.aov is None):
            obs_pay = calib["revenue"] / conv
            payout = w * obs_pay + (1 - w) * payout
        calibrated = True
    return {
        "type": typ, "cvr": cvr, "close": close, "payout": payout,
        "us_share": us_share, "assumed": assumed, "calibrated": calibrated, "calib_n": n,
    }


def _band(x: float, bands: list[tuple[float, int]], default: int = 0) -> int:
    for threshold, score in bands:
        if x >= threshold:
            return score
    return default


def _band_le(x: float, bands: list[tuple[float, int]], default: int = 0) -> int:
    for threshold, score in bands:
        if x <= threshold:
            return score
    return default


def score(c: Candidate, settings: Optional[dict] = None, calib: Optional[dict] = None) -> dict[str, Any]:
    s = {**data.DEFAULTS, **(settings or {})}
    p = resolve(c, s, calib)
    cpc = max(c.cpc, 0.01)
    roi = s["target_roi"]

    epc = p["cvr"] * p["payout"]
    ratio = epc / cpc
    be_payout = (1 + roi) * cpc / p["cvr"]
    be_cvr = (1 + roi) * cpc / p["payout"]
    clicks_to_5 = 5 / (p["cvr"] * p["close"])
    cost_to_5 = clicks_to_5 * cpc

    g = gates(c, s)
    label, _ = split_domain(c.domain)
    toks = tokens(label)

    headroom = _band(ratio, [(3, 5), (2, 4), (1.5, 3), (1.25, 2), (1.0, 1)])
    speed = _band_le(cost_to_5, [(150, 5), (300, 4), (600, 3), (1200, 2), (2500, 1)])
    auction = _band_le(c.comp, [(50, 5), (65, 4), (80, 3), (90, 2)], default=1)
    if c.big_brand_serp:
        auction = max(0, auction - 1)
    intent = {"lead": 4, "b2b": 3, "ecom": 3}[p["type"]]
    offer = max(0, min(5, int(c.offer_confidence)))
    build = {"lead": 5, "b2b": 4, "ecom": 3}[p["type"]]

    resale = 2
    resale += 1 if len(toks) <= 2 else 0
    resale += 1 if len(label) <= 14 else 0
    resale += 1 if c.volume_global >= 20000 else 0
    resale += 1 if c.backlinks >= 50 else 0
    resale -= 2 if any(x["gate"] == "name_quality" and x["status"] == "flag" for x in g) else 0
    resale -= 1 if len(toks) >= 4 else 0
    resale = max(0, min(5, resale))

    sub = {"headroom": headroom, "speed": speed, "auction": auction, "intent": intent,
           "offer": offer, "build": build, "resale": resale}
    composite = round(sum(data.WEIGHTS[k] * v for k, v in sub.items()), 2)
    failed = [x["gate"] for x in g if x["status"] == "fail"]

    return {
        "domain": c.domain,
        "type": p["type"],
        "gates": g,
        "gates_passed": not failed,
        "failed_gates": failed,
        "subscores": sub,
        "composite": composite,
        "rank_eligible": not failed,
        "economics": {
            "cpc": cpc,
            "epc": round(epc, 3),
            "epc_to_cpc": round(ratio, 2),
            "assumed_payout_per_conversion": round(p["payout"], 2),
            "assumed_cvr": round(p["cvr"], 4),
            "breakeven_payout_per_conversion": round(be_payout, 2),
            "breakeven_cvr_at_assumed_payout": round(be_cvr, 4),
            "target_roi": roi,
            "clicks_to_5_clients": round(clicks_to_5),
            "cost_to_5_clients": round(cost_to_5),
        },
        "assumptions": p["assumed"],
        "calibrated": p["calibrated"],
        "calibration_n": p["calib_n"],
    }
