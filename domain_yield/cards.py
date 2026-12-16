"""Yield Card: the one object agents and humans both consume."""
from __future__ import annotations

from typing import Any, Optional

from . import data
from .ledger import Ledger
from .scoring import Candidate, resolve, score
from .yieldmodel import estimate


def candidate_from_dict(d: dict[str, Any]) -> Candidate:
    allowed = Candidate.__dataclass_fields__.keys()
    return Candidate(**{k: v for k, v in d.items() if k in allowed})


def yield_card(c: Candidate, settings: Optional[dict] = None, ledger: Optional[Ledger] = None,
               monthly_ad_budget: Optional[float] = None) -> dict[str, Any]:
    s = {**data.DEFAULTS, **(settings or {})}
    typ = c.type or resolve(c, s)["type"]
    calib = ledger.category_stats(c.category or typ) if ledger else None
    sc = score(c, s, calib)
    est = estimate(c, s, calib, monthly_ad_budget)
    if not sc["gates_passed"]:
        verdict = "skip: failed " + ", ".join(sc["failed_gates"])
    elif est["best_use"] == "do_not_buy_at_these_inputs":
        verdict = "skip: no use is profitable at these inputs"
    elif sc["composite"] >= 3.5:
        verdict = "test: strong candidate"
    elif sc["composite"] >= 3.0:
        verdict = "test: only with a pre-sold buyer"
    else:
        verdict = "watch: weak at current inputs"
    return {
        "domain": c.domain,
        "verdict": verdict,
        "type": sc["type"],
        "composite_score_0_to_5": sc["composite"],
        "gates": sc["gates"],
        "subscores": sc["subscores"],
        "economics": sc["economics"],
        "yield": est,
        "inputs": {
            "cpc": c.cpc, "volume_global": c.volume_global, "comp": c.comp,
            "age_year": c.age_year, "backlinks": c.backlinks, "status": c.status,
            "notes": c.notes,
        },
        "provenance": {
            "model_version": data.MODEL_VERSION,
            "assumptions": sc["assumptions"],
            "calibrated": sc["calibrated"],
            "calibration_n": sc["calibration_n"],
            "data_sources": ["user-supplied keyword-tool fields (global volume, CPC, COMP)"],
            "disclaimer": "Estimates come from a model with listed assumptions, not measured outcomes. "
                          "Replace assumptions with real offers and log outcomes to calibrate.",
        },
    }
