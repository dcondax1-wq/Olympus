"""k-cap: the whole Kalshi agency together after the 12-26 merge: every strategy loads, nothing can send an order, the ledger is untouched, the ranking adds up. No network."""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "kalshi26", "k-cap"))
from kalshilab import base, execution, store  # noqa: E402
import kx  # noqa: E402

RANK = os.path.join(ROOT, "research", "kalshi26", "ranking.json")


def test_every_strategy_loads_with_its_own_id():
    s, bad = base.load_strategies()
    assert bad == [], bad
    ids = [x.id for x in s]
    assert len(ids) == len(set(ids)) and "metals_clock" in ids and "ladder" in ids
    for x in s:
        assert 0 <= x.level <= 5 and x.name


def test_real_orders_are_still_off(tmp_path):
    e = execution.Executor(folder=str(tmp_path))
    assert e.why_off().startswith("no order transport")
    e.authorize(execution.PHRASE)
    assert e.why_off()
    pat = re.compile(r"portfolio/orders|KALSHI-ACCESS|method\s*=\s*[\"'](POST|PUT|DELETE)", re.I)
    files = glob.glob(ROOT + "/kalshilab/**/*.py", recursive=True) + glob.glob(ROOT + "/research/kalshi26/**/*.py", recursive=True)
    hit = [os.path.relpath(f, ROOT) for f in files if pat.search(open(f, encoding="utf-8").read())]
    assert hit == [], hit


def test_the_shared_ledger_is_whole():
    f = os.path.join(ROOT, "kalshilab", "ledger", "signals-2026-12.jsonl")
    rows = [json.loads(x) for x in open(f, encoding="utf-8") if x.strip()]
    assert rows and [r["i"] for r in rows] == list(range(len(rows)))
    assert all(a["hash"] == b["prev"] for a, b in zip(rows, rows[1:]))
    # tonight's lanes add nothing to it: compared with the branch point when git knows it
    r = subprocess.run(["git", "diff", "--name-only", "23cfd2dd", "HEAD", "--", "kalshilab/ledger", "kalshilab/execution.py"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        assert r.stdout.strip() == ""


def test_every_lane_file_is_real_json_with_items():
    for f in glob.glob(os.path.join(ROOT, "research", "wave1226", "k-*.json")):
        d = json.load(open(f, encoding="utf-8"))
        assert d["lane"] and d["summary"] and isinstance(d["items"], list), f
        assert all(i.get("t") and i.get("k") in ("new", "fix", "found", "test", "result") for i in d["items"]), f


def test_the_check_kit():
    assert kx.fee(.5, 1) == .0175 and kx.fee(.52, 1) == .0175 and kx.fee(.5, 100) == 1.75
    p, lo, hi, z = kx.boot([.5, -.5] * 50, [.5] * 100, [i // 2 for i in range(100)], B=500)
    assert p == lo == hi == 0 and z == 1
    d, n = kx.weekly(100, .10, .53, 1000, 14)
    assert n == 3 and abs(d - 4.2) < 1e-9
    assert kx.weekly(1000, .10, .53, 5, 14)[1] == 5


def test_the_ranking_adds_up():
    r = json.load(open(RANK, encoding="utf-8"))
    rows = r["strategies"]
    assert rows and [x["rank"] for x in rows] == list(range(1, len(rows) + 1))
    for x in rows:
        assert x["verdict"] in ("paper", "watch", "dead", "guard") and x["n"] is not None and x["why"]
        for b in ("100", "1000"):
            w = x["perWeek"][b]
            assert w["low"] <= w["mid"], x["id"]
        if x["verdict"] == "dead":
            assert x["perWeek"]["100"]["mid"] <= 0, x["id"]
    mids = [x["perWeek"]["1000"]["mid"] for x in rows if x["verdict"] == "paper"]
    assert mids == sorted(mids, reverse=True)
