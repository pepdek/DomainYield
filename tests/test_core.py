import asyncio, tempfile, os
import pytest
from domain_yield.scoring import Candidate, score, tokens
from domain_yield.yieldmodel import estimate
from domain_yield.ledger import Ledger
from domain_yield.importer import parse_table, parse_number
from domain_yield.cards import yield_card

def test_breakeven_arithmetic():
    c = Candidate("WrappingAuto.com", cpc=1.5, volume_global=201000, type="lead", payout=45, cvr=0.10, close_rate=0.2)
    r = score(c)["economics"]
    assert r["breakeven_payout_per_conversion"] == pytest.approx(1.25 * 1.5 / 0.10, abs=0.01)  # 18.75
    assert r["epc"] == pytest.approx(4.5)
    assert r["clicks_to_5_clients"] == round(5 / (0.10 * 0.2))  # 250

def test_gates_fail():
    for name in ["CarTitleLoans.com", "TeslaDealer.com", "WeightLossPills.com", "ParisHotels.com"]:
        c = Candidate(name, cpc=1.0, volume_global=10000)
        assert not score(c)["gates_passed"], name
    assert score(Candidate("FlatTireRepairs.com", cpc=1.0, volume_global=10000))["gates_passed"]

def test_budget_gate():
    assert "test_budget" in score(Candidate("RefinancingCar.com", cpc=13.04, volume_global=5000))["failed_gates"]
    assert "test_budget" not in score(Candidate("A.com", cpc=2.9, volume_global=5000))["failed_gates"]

def test_short_brand_token_no_false_positive():
    # 'ford' must match whole token only
    assert score(Candidate("AffordableWraps.com", cpc=1, volume_global=1000))["gates_passed"]
    assert not score(Candidate("FordParts.com", cpc=1, volume_global=1000))["gates_passed"]

def test_estimate_ordering_and_cap():
    c = Candidate("X.com", cpc=1.0, volume_global=1000, type="lead")
    e = estimate(c)["scenarios"]["lead_rent"]
    assert e["low"] <= e["mid"] <= e["high"]
    assert e["capped_by_volume"] is True  # 1000*0.4*0.06 = 24 clicks << 1000 budget

def test_ledger_and_calibration():
    with tempfile.TemporaryDirectory() as d:
        L = Ledger(os.path.join(d, "t.db"))
        for i in range(4):
            L.log_outcome(f"d{i}.com", spend=50, clicks=100, conversions=1, revenue=45, category="tire")
        s = L.summary("tire")
        assert s["totals"]["spend"] == 200 and s["totals"]["revenue"] == 180
        st = L.category_stats("tire")
        assert st["n_domains"] == 4 and st["clicks"] == 400
        c = Candidate("Z.com", cpc=1.0, volume_global=50000, type="lead", category="tire")
        base = score(c)
        cal = score(c, calib=st)
        assert cal["calibrated"] and not base["calibrated"]
        assert cal["economics"]["assumed_cvr"] < base["economics"]["assumed_cvr"]  # observed 0.25% pulls cvr down
        with pytest.raises(ValueError):
            L.log_outcome("bad.com", clicks=5, conversions=9)

def test_importer():
    assert parse_number("12.1K") == 12100 and parse_number("-") is None
    txt = "Domain\tABY\tBL\tSG\tCPC\tCOMP\tStatus\nFlatTireRepairs.com\t2011\t5\t12.1K\t3.28\t65\tavailable\nnot a row\n"
    r = parse_table(txt)
    assert len(r) == 1 and r[0].volume_global == 12100 and r[0].cpc == 3.28

def test_card_shape():
    card = yield_card(Candidate("FlatTireRepairs.com", cpc=3.28, volume_global=12100, comp=65, type="lead"))
    for k in ("verdict", "gates", "economics", "yield", "provenance"):
        assert k in card
    assert card["provenance"]["assumptions"]

def test_server_tools():
    from domain_yield import server
    tools = asyncio.run(server.server.list_tools())
    names = {t.name for t in tools}
    assert {"import_drop_list", "yield_card_for", "score_batch", "log_outcome", "backorder", "deploy_site"} <= names

def test_board_ranks_and_hides_skips(tmp_path):
    from domain_yield.board import main
    import re, json
    out = tmp_path / "b.html"
    assert main(["sample_drops.tsv", "-o", str(out)]) == 0
    page = out.read_text()
    rows = json.loads(re.search(r"const rows=(.*?);let sk=", page, re.S).group(1))
    assert len(rows) == 8
    skipped = {r["domain"] for r in rows if r["skip"]}
    assert {"CarTitlesLoans.com", "TeslaDealerSeattle.com"} <= skipped
    first_skip = next(i for i, r in enumerate(rows) if r["skip"])
    assert all(r["skip"] for r in rows[first_skip:])           # skips sorted last
    top = [r["score"] for r in rows[:first_skip]]
    assert top == sorted(top, reverse=True)
    assert "</script><script" not in page


def test_site_outputs(tmp_path):
    import json, os, re, subprocess, sys, pathlib, jsonschema
    root = pathlib.Path(__file__).parent.parent
    env = dict(os.environ, OUT_DIR=str(tmp_path), BASE_URL="https://example.test")
    subprocess.run([sys.executable, "build_site.py"], cwd=root, check=True, capture_output=True, env=env)
    site = tmp_path
    board = json.loads((site / "data/board.json").read_text())
    schema = json.loads((site / "data/board.schema.json").read_text())
    jsonschema.validate(board, schema)
    assert len(board["rows"]) == 10 and board["meta"]["kind"] == "sample"
    cards = json.loads((site / "data/cards.json").read_text())["cards"]
    assert all(c["provenance"]["assumptions"] is not None for c in cards)
    llms = (site / "llms.txt").read_text()
    assert llms.startswith("# DomainDelver") and "\n> " in llms and "https://example.test/data/board.json" in llms
    agents = (site / "for-agents.html").read_text()
    assert "not live yet" in agents and "/llms.txt" in agents
    idx = (site / "index.html").read_text()
    assert "mailto:" not in idx and not re.search(r"[\w.]+@[\w.]+\.\w+", idx)
    assert "id=buy-board" in idx and (site / "config.js").exists()
    assert "netlify.app" not in "".join(p.read_text() for p in site.glob("*.html")) + (site / "llms.txt").read_text()


def test_site_seo(tmp_path):
    import json, os, re, subprocess, sys, pathlib
    root = pathlib.Path(__file__).parent.parent
    env = dict(os.environ, OUT_DIR=str(tmp_path), BASE_URL="https://example.test")
    subprocess.run([sys.executable, "build_site.py"], cwd=root, check=True, capture_output=True, env=env)
    pages = ["index.html", "board.html", "for-agents.html", "methodology.html", "404.html"]
    titles = set()
    for name in pages:
        h = (tmp_path / name).read_text()
        assert len(re.findall(r"<h1[ >]", h)) == 1, name
        t = re.search(r"<title>(.*?)</title>", h).group(1)
        d = re.search(r'name=description content="(.*?)"', h).group(1)
        assert 10 < len(t) <= 60 and 50 < len(d) <= 160, (name, len(t), len(d))
        titles.add(t)
        assert re.search(r'rel=canonical href="https://example\.test/', h) and "<main" in h and "<html lang=en" in h
        assert "og:image" in h and "width=device-width" in h
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h):
            json.loads(blob)
    assert len(titles) == len(pages)
    # board rows are in the HTML, not only in JS, so crawlers that do not run JavaScript see them
    assert "WrappingAuto.com" in (tmp_path / "board.html").read_text().split("<script>")[0]
    robots = (tmp_path / "robots.txt").read_text()
    for bot in ["OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "PerplexityBot", "Googlebot"]:
        assert f"User-agent: {bot}\nAllow: /" in robots
    assert "Sitemap: https://example.test/sitemap.xml" in robots
    for loc in re.findall(r"<loc>https://example\.test(.*?)</loc>", (tmp_path / "sitemap.xml").read_text()):
        assert (tmp_path / ("index.html" if loc == "/" else loc.lstrip("/"))).exists(), loc
    assert (tmp_path / "og.png").exists() and (tmp_path / "404.html").exists()


def test_agent_prompt(tmp_path):
    import os, subprocess, sys, pathlib
    root = pathlib.Path(__file__).parent.parent
    env = dict(os.environ, OUT_DIR=str(tmp_path), BASE_URL="https://example.test")
    subprocess.run([sys.executable, "build_site.py"], cwd=root, check=True, capture_output=True, env=env)
    txt = (tmp_path / "agent-prompt.txt").read_text()
    assert "https://example.test/data/board.json" in txt and "assumed" in txt and "not live yet" in txt
    assert "SAMPLE" in txt and "not advice to buy" in txt
    assert "agent-prompt" in (tmp_path / "for-agents.html").read_text() and "agent-prompt.txt" in (tmp_path / "llms.txt").read_text()
