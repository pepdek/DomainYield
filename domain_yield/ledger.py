"""Outcome ledger: the moat.

Every domain you test logs spend, clicks, conversions and revenue here. Those
labels calibrate the yield model per category (see scoring.resolve).
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS domains (
    name TEXT PRIMARY KEY,
    category TEXT,
    type TEXT,
    cost REAL DEFAULT 0,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT NOT NULL,
    period_start TEXT,
    period_end TEXT,
    spend REAL DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    conversions INTEGER DEFAULT 0,
    revenue REAL DEFAULT 0,
    channel TEXT DEFAULT 'ppc',
    notes TEXT,
    logged_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_outcomes_domain ON outcomes(domain);
"""


def default_path() -> str:
    return os.environ.get("DOMAIN_YIELD_DB", "ledger.db")


class Ledger:
    def __init__(self, path: Optional[str] = None):
        self.path = path or default_path()
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def log_outcome(self, domain: str, spend: float = 0.0, clicks: int = 0, conversions: int = 0,
                    revenue: float = 0.0, category: Optional[str] = None, type: Optional[str] = None,
                    cost: Optional[float] = None, period_start: Optional[str] = None,
                    period_end: Optional[str] = None, channel: str = "ppc", notes: str = "") -> dict[str, Any]:
        for name, v in (("spend", spend), ("clicks", clicks), ("conversions", conversions), ("revenue", revenue)):
            if v < 0:
                raise ValueError(f"{name} must be >= 0")
        if conversions > clicks > 0:
            raise ValueError("conversions cannot exceed clicks for a click-based channel")
        self.db.execute(
            "INSERT INTO domains(name, category, type, cost, notes) VALUES(?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET "
            "category=COALESCE(excluded.category, domains.category), "
            "type=COALESCE(excluded.type, domains.type), "
            "cost=COALESCE(excluded.cost, domains.cost)",
            (domain, category, type, cost, notes),
        )
        self.db.execute(
            "INSERT INTO outcomes(domain, period_start, period_end, spend, clicks, conversions, revenue,"
            " channel, notes, logged_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (domain, period_start, period_end, spend, clicks, conversions, revenue, channel, notes,
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        self.db.commit()
        return self.domain_summary(domain)

    def domain_summary(self, domain: str) -> dict[str, Any]:
        r = self.db.execute(
            "SELECT COALESCE(SUM(spend),0) spend, COALESCE(SUM(clicks),0) clicks, "
            "COALESCE(SUM(conversions),0) conv, COALESCE(SUM(revenue),0) revenue, COUNT(*) rows "
            "FROM outcomes WHERE domain=?", (domain,)).fetchone()
        d = self.db.execute("SELECT * FROM domains WHERE name=?", (domain,)).fetchone()
        cost = (d["cost"] or 0) if d else 0
        total_cost = r["spend"] + cost
        return {
            "domain": domain,
            "category": d["category"] if d else None,
            "type": d["type"] if d else None,
            "spend": round(r["spend"], 2), "clicks": r["clicks"], "conversions": r["conv"],
            "revenue": round(r["revenue"], 2), "domain_cost": round(cost, 2),
            "profit": round(r["revenue"] - total_cost, 2),
            "roi": round((r["revenue"] - total_cost) / total_cost, 3) if total_cost else None,
            "cvr": round(r["conv"] / r["clicks"], 4) if r["clicks"] else None,
            "cpc": round(r["spend"] / r["clicks"], 3) if r["clicks"] else None,
            "epc": round(r["revenue"] / r["clicks"], 3) if r["clicks"] else None,
            "reports": r["rows"],
        }

    def category_stats(self, category: Optional[str]) -> Optional[dict[str, Any]]:
        if not category:
            return None
        r = self.db.execute(
            "SELECT COUNT(DISTINCT d.name) n, COALESCE(SUM(o.clicks),0) clicks, "
            "COALESCE(SUM(o.conversions),0) conv, COALESCE(SUM(o.revenue),0) revenue, "
            "COALESCE(SUM(o.spend),0) spend "
            "FROM domains d JOIN outcomes o ON o.domain=d.name "
            "WHERE (d.category=? OR d.type=?) AND o.clicks>0", (category, category)).fetchone()
        if not r or not r["n"]:
            return None
        return {"n_domains": r["n"], "clicks": r["clicks"], "conversions": r["conv"],
                "revenue": r["revenue"], "spend": r["spend"]}

    def summary(self, category: Optional[str] = None) -> dict[str, Any]:
        q = "SELECT name FROM domains"
        args: tuple = ()
        if category:
            q += " WHERE category=? OR type=?"
            args = (category, category)
        names = [row["name"] for row in self.db.execute(q, args)]
        rows = [self.domain_summary(n) for n in names]
        tot = {k: round(sum(r[k] for r in rows), 2) for k in ("spend", "revenue", "profit", "clicks", "conversions")}
        return {"domains_tracked": len(rows), "totals": tot, "domains": rows}
