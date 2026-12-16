"""Yield estimate: what a domain might earn per month under each use.

Ranges, not points. Confidence is "model" until the ledger calibrates the
inputs for this category, then "calibrated (n=...)".
"""
from __future__ import annotations

import math
from typing import Any, Optional

from . import data
from .scoring import Candidate, resolve


def _round(x: float) -> float:
    return round(x, 2)


def estimate(c: Candidate, settings: Optional[dict] = None, calib: Optional[dict] = None,
             monthly_ad_budget: Optional[float] = None) -> dict[str, Any]:
    s = {**data.DEFAULTS, **(settings or {})}
    budget = float(monthly_ad_budget if monthly_ad_budget is not None else s["monthly_ad_budget"])
    p = resolve(c, s, calib)
    cpc = max(c.cpc, 0.01)

    us_vol = c.volume_global * p["us_share"]
    capacity = us_vol * s["paid_click_share"]  # clicks/month you can realistically buy

    def run(cvr_m: float, pay_m: float, cpc_m: float) -> tuple[float, float, float]:
        eff_cpc = cpc * cpc_m
        clicks = min(budget / eff_cpc, capacity)
        conv = clicks * p["cvr"] * cvr_m
        revenue = conv * p["payout"] * pay_m
        spend = clicks * eff_cpc
        return revenue - spend - s["fixed_monthly"], clicks, spend

    low, _, _ = run(0.5, 0.8, 1.25)
    mid, clicks_mid, spend_mid = run(1.0, 1.0, 1.0)
    high, _, _ = run(1.5, 1.25, 0.85)

    conf = f"calibrated (n={p['calib_n']})" if p["calibrated"] else "model (assumed inputs)"
    primary = "affiliate" if p["type"] == "ecom" else "lead_rent"
    unit_word = "sale" if p["type"] == "ecom" else "lead"

    scenarios: dict[str, Any] = {
        primary: {
            "low": _round(low), "mid": _round(mid), "high": _round(high),
            "unit": "USD/month net of ad spend",
            "confidence": conf,
            "basis": (f"${budget:.0f}/mo budget at ${cpc:.2f} CPC; "
                      f"{p['cvr']:.1%} click->{unit_word}; ${p['payout']:.2f} per {unit_word}; "
                      f"click capacity ~{capacity:.0f}/mo from ~{us_vol:.0f} US searches"),
            "capped_by_volume": bool(capacity < budget / cpc),
            "modeled_clicks_mid": round(clicks_mid),
            "modeled_spend_mid": _round(spend_mid),
        }
    }

    caps = s["typein_capture"]
    rpv = cpc * s["park_rev_per_visit_cpc_share"]
    park = [us_vol * k * rpv - s["park_fixed_monthly"] for k in caps]
    scenarios["park"] = {
        "low": _round(park[0]), "mid": _round(park[1]), "high": _round(park[2]),
        "unit": "USD/month",
        "confidence": "model (assumed inputs)",
        "basis": f"{caps[0]:.1%}-{caps[2]:.1%} of US searches land on a parked page at ~${rpv:.3f}/visit",
    }

    m = s["flip_multiples"]
    scenarios["site_flip_projected"] = {
        "low": _round(m[0] * max(low, 0)), "mid": _round(m[1] * max(mid, 0)),
        "high": _round(m[2] * max(high, 0)),
        "unit": "USD one-time, projected",
        "confidence": "low: only realizable after about 3 months of proven profit",
        "basis": f"{m[0]}-{m[2]}x monthly net profit of the {primary} scenario",
    }
    scenarios["domain_only_flip"] = {
        "low": None, "mid": None, "high": None,
        "unit": "USD one-time",
        "confidence": "uncalibrated",
        "basis": "Needs sold-price comps (e.g. NameBio) to estimate; the CPC x volume x COMP shortcut is not a price.",
    }

    candidates = {k: v["mid"] for k, v in scenarios.items() if k in (primary, "park")}
    best = max(candidates, key=candidates.get)
    return {
        "monthly_ad_budget": budget,
        "us_volume_estimate": round(us_vol),
        "paid_click_capacity": round(capacity),
        "best_use": best if candidates[best] > 0 else "do_not_buy_at_these_inputs",
        "scenarios": scenarios,
        "assumptions": p["assumed"],
        "kill_rule": f"Kill if 0 conversions after {max(40, math.ceil(3 / p['cvr']))} clicks.",
        "scale_rule": f"Scale when EPC >= ${(1 + s['target_roi']) * cpc:.2f} "
                      f"(1.25x CPC) over at least {s['min_clicks']} clicks.",
    }
