# Domain Yield (v0)

Category: **domain yield intelligence**. Find, score, estimate yield, backorder, deploy, log outcomes.
An MCP server (stdio) plus a Python core.

## Install and run
    pip install -e .            # needs mcp>=2
    domain-yield-mcp            # stdio MCP server
    DOMAIN_YIELD_DB=ledger.db   # ledger location (SQLite)

Claude Desktop config: `{"mcpServers":{"domain-yield":{"command":"domain-yield-mcp"}}}`

## Tools
| Stage | Tool | Status |
|---|---|---|
| find | `import_drop_list` | works (paste ExpiredDomains table) |
| score + estimate | `yield_card_for`, `score_batch` | works |
| backorder | `backorder` | STUB, places no order |
| deploy | `generate_landing_page` works; `deploy_site` STUB | partial |
| log outcomes | `log_outcome`, `ledger_summary` | works |

## What is real and what is assumed
Every number in a Yield Card is derived from inputs you pass (CPC, volume, COMP) plus
**priors in `domain_yield/data.py`** (payout, CVR, US share of global volume, capture rates).
Priors are guesses until the ledger has 3+ domains and 150+ clicks in a category, after
which observed CVR/payout are blended in (shrinkage). Cards list every assumption used.
The trademark and restricted-category gates are keyword heuristics, not legal clearance.
Paid-ad tests validate the offer and page, not the domain itself.

## Test / demo
    pytest -q
    python run_shortlist.py     # writes cards.json and report.html
    python -m domain_yield.board sample_drops.tsv -o board.html   # ranked Yield Board
