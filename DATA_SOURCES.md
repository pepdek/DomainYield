# Data sources (researched 2026-12-15; verify prices and terms before relying on them)

| Need | Source | Access / cost (as found) | Notes |
|---|---|---|---|
| Registered-domain lists (gTLDs) | ICANN CZDS zone files | Free after approval; one download per TLD per 24h; users sign a terms agreement | gTLDs only, not ccTLDs. Shows what is registered, not metrics. |
| Drops and auctions | CatchDoms API/MCP (26 platforms) | Free MCP tier; paid API | Existing competitor and a possible data source. |
| Drops and auctions | GoDaddy Auctions expiry APIs; DropCatch/NameJet/SnapNames download pages | Per-platform terms | Direct, no middleman. |
| Expiring/dropped feeds | WhoisFreaks | Paid; free daily list reported | Check current terms. |
| Backlinks | DataForSEO Backlinks API | Pay-as-you-go, about $0.024/request + $0.000036/row; minimum commitment $50-100 | Cheapest per-row option found. |
| Backlinks / authority | Majestic API | API tier about $400/mo | Expensive for a startup. |
| Backlinks / authority | Ahrefs API | Lite plan $129/mo for 200k units, 100 rows/request | Also has an MCP server. |
| Keyword volume / CPC | DataForSEO Keywords Data API | From about $0.05 per 1,000 keywords | Same account as backlinks. |
| Sales comps | NameBio | Free 25 results/search; paid tiers | Free keyword stats spreadsheet on its API page. Check terms before redistribution. |
| ExpiredDomains.net | no official API | Scraping falls under its terms | Do not build the product on scraping it. |

## MCPs to use (build vs. connect)
- Own server (this repo): score, estimate yield, ledger.
- Connect, do not rebuild: CatchDoms MCP (drops), DataForSEO (backlinks, keywords), Ahrefs MCP if a plan exists, Unstoppable Domains MCP (registration/backorder).
- Not found: an MCP for NameBio comps or Wayback history. Build thin wrappers if needed.
