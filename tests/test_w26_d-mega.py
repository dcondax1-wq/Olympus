"""Wave 12-26, d-mega: the Engine room and Titans hubs. python -X utf8 tests/test_w26_d-mega.py  (no network, under 5 s)"""
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import engine_build as E  # noqa: E402
from tools.hubs import titans_build as T  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
load = lambda p: json.load(open(p, encoding="utf-8"))  # noqa: E731


def test_pull_is_share_times_move():
    top = [{"t": "A", "name": "A", "w": 10}, {"t": "B", "name": "B", "w": 5, "in": "2026-01-07"}]
    px = {k: {"2026-01-05": [100, 9], "2026-01-06": [110, 9], "2026-01-07": [110, 0 if k == "A" else 9]} for k in "AB"}
    nq = {"2026-01-05": 20000, "2026-01-06": 20200, "2026-01-07": 20200}
    r = E.pulls(top, px, nq, sorted(nq), "2026-01-05")
    assert r[0]["p"] == [200.0, None]             # 10% x +10% x 20,000; B had not joined yet
    assert r[1]["p"][0] is None and r[1]["p"][1] == 0.0          # A: no trade that day = no price, never a zero


def test_quarters_from_year_to_date():
    f = lambda s, e, v, form="10-Q": {"start": s, "end": e, "val": v, "form": form, "filed": e}  # noqa: E731
    q = T.quarters([f("2025-01-01", "2025-03-31", 10), f("2025-01-01", "2025-06-30", 25), f("2025-01-01", "2025-09-30", 45), f("2025-01-01", "2025-12-31", 70, "10-K")])
    assert q == {"2025-03-31": 10, "2025-06-30": 15, "2025-09-30": 20, "2025-12-31": 25}
    assert T.ttm(q) == {"2025-12-31": 70}
    q = T.quarters([f("2025-01-01", "2025-03-31", 1), f("2025-04-01", "2025-06-30", 2), f("2025-07-01", "2025-09-30", 3), f("2025-01-01", "2025-12-31", 10, "10-K")])
    assert q["2025-12-31"] == 4                   # the fourth quarter is never filed alone
    del q["2025-06-30"]
    assert T.ttm(q) == {}                         # a hole is never added over


def test_files():
    e, t = (load(os.path.join(WEB, "nq", "hubs", x + ".json")) for x in ("engine", "titans"))
    for d, i in ((e, "engine"), (t, "titans")):
        assert d["id"] == i and d["source"] and d["asof"] and os.path.getsize(os.path.join(WEB, "nq", "hubs", i + ".json")) < 200_000
    assert len(e["cos"]) == 15 and all(len(r["p"]) == 15 for r in e["days"])
    assert e["fit"]["corr"] > 0.9                 # the pistons really follow the index
    ant = [c["t"] for c in e["cos"]].index("ANT")
    assert all(r["p"][ant] is None for r in e["days"] if r["d"] < "2026-12-21")
    for c in t["cos"]:
        assert len(c["q"]) == len(t["qs"])
        assert all(v is None or (v[0] > 0 and (v[1] is None or v[1] < v[0])) for v in c["q"])
    w = load(os.path.join(ROOT, "tools", "hubs", "ndx_weights.json"))
    for c in w["top"]:                            # the earnings radar's 8 agree with the engine's 15
        if c["t"] in w["weights"]:
            assert abs(c["w"] - w["weights"][c["t"]]) < 0.06


def test_offline_keeps_the_last_file():
    with tempfile.TemporaryDirectory() as tmp:
        for h in ("engine", "titans"):
            out = os.path.join(tmp, h + ".json")
            assert subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "hubs", h + "_build.py"), "--offline", "--out", out], capture_output=True).returncode == 0
            assert load(out)["id"] == h


def test_pages():
    for h in ("engine", "titans"):
        s = open(os.path.join(WEB, "renaissance", "hubs", h + ".html"), encoding="utf-8").read()
        assert "data-theme-slot" in s and "What it cannot tell you" in s and "Source:" in s and not re.search(r"https?://", s)
    html = open(os.path.join(WEB, "renaissance", "hubs", "engine.html"), encoding="utf-8").read()      # every id the script fills is on the page
    js = open(os.path.join(WEB, "renaissance", "hubs", "s_engine.js"), encoding="utf-8").read()
    for i in set(re.findall(r"getElementById\('(\w+)'\)", js)):
        assert f'id="{i}"' in html, i


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
