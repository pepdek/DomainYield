"""Parse an ExpiredDomains.net-style table (pasted or exported) into Candidates."""
from __future__ import annotations

import re
from typing import Optional

from .scoring import Candidate

_NUM = re.compile(r"^\s*(-?[\d.,]+)\s*([KkMm])?\s*$")
HEADERS = {"domain", "le", "aby", "bl", "sg", "cpc", "comp", "status"}
FIXED_ORDER = ["domain", "le", "aby", "bl", "sg", "cpc", "comp", "status"]


def parse_number(s: Optional[str]) -> Optional[float]:
    if s is None:
        return None
    s = s.strip()
    if s in ("", "-", "--"):
        return None
    m = _NUM.match(s)
    if not m:
        return None
    try:
        v = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    mult = {"k": 1e3, "m": 1e6}.get((m.group(2) or "").lower(), 1)
    return v * mult


def _split(line: str, delim: Optional[str]) -> list[str]:
    if delim:
        return [x.strip() for x in line.split(delim)]
    return [x.strip() for x in re.split(r"\s{2,}", line.strip())]


def parse_table(text: str) -> list[Candidate]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return []
    first = lines[0]
    delim = "\t" if "\t" in first else (";" if ";" in first else ("," if "," in first else None))
    head = [h.lower() for h in _split(first, delim)]
    has_header = len(set(head) & HEADERS) >= 3
    cols = head if has_header else FIXED_ORDER
    body = lines[1:] if has_header else lines

    out: list[Candidate] = []
    for ln in body:
        cells = _split(ln, delim)
        row = {cols[i]: cells[i] for i in range(min(len(cols), len(cells)))}
        dom = row.get("domain", "")
        if not re.search(r"\.[a-z]{2,}$", dom, re.I):
            continue
        sg = parse_number(row.get("sg"))
        cpc = parse_number(row.get("cpc"))
        if sg is None or cpc is None:
            continue
        aby = parse_number(row.get("aby"))
        out.append(Candidate(
            domain=dom,
            cpc=cpc,
            volume_global=sg,
            comp=parse_number(row.get("comp")) or 50.0,
            age_year=int(aby) if aby else None,
            backlinks=int(parse_number(row.get("bl")) or 0),
            status=(row.get("status") or "unknown").lower(),
        ))
    return out
