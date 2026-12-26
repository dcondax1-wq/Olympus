"""Lane d-newbiz (wave 12-26): the hubs newbiz (Census filings) and trades (BLS wages). Files, pages and the builders' arithmetic.
    python -X utf8 tests/test_w26_d-newbiz.py      (about 1 s, no network, writes nothing)"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "renaissance", "hubs")
from tools.hubs import newbiz_build as N, trades_build as T  # noqa: E402


def read(*p):
    return open(os.path.join(*p), encoding="utf-8").read()


def main():
    d, t = (json.loads(read(WEB, "nq", "hubs", f"{x}.json")) for x in ("newbiz", "trades"))
    # 1. newbiz: 51 places, and every total is the sum of its parts
    S = d["states"]
    assert len(S) == 51 == len(d["geo"]) == len(d["pop"]) and [s["s"] for s in S] == sorted(d["geo"])
    f = d["frames"][-1]
    assert [f["y"], f["w"]] == d["week"] and f["n"] == [s["now"] for s in S] and f["h"] == [s["likely"] for s in S]
    assert d["us"]["now"] == sum(f["n"]) and d["us"]["year"] == sum(s["year"] for s in S) and all(0 < h <= n for q in d["frames"] for n, h in zip(q["n"], q["h"]))
    assert abs(d["formed"]["pct"] - 100 * d["formed"]["with_payroll_in_a_year"] / d["formed"]["applications"]) < 0.06
    # 2. the 4-week frames on made-up weeks: 9 full weeks -> 2 frames, the odd week is dropped, a half-reported week is skipped
    st = sorted(N.FIP.values())
    rs = [{"Year": "2025", "Week": str(w), "State": s, "BA_NSA": str(w)} for w in range(1, 10) for s in st] + [{"Year": "2025", "Week": "10", "State": "MD", "BA_NSA": "9"}]
    F, ks, wk = N.frames(rs, "BA_NSA")
    assert [(y, w, v["MD"]) for y, w, v in F] == [(2025, 5, 2 + 3 + 4 + 5), (2025, 9, 6 + 7 + 8 + 9)] and N.year_ago(ks, wk, "MD") is None
    # 3. trades: 20 rows, growth and pay follow from the yearly series, the site price is the price book's
    Y = t["years"]
    assert len(t["trades"]) == len(T.TRADES) == 20 and Y == list(range(Y[0], Y[-1] + 1)) and t["asof"] == str(Y[-1])
    for x in t["trades"]:
        a, b = x["shops"][Y.index(2019)], x["shops"][-1]
        assert len(x["shops"]) == len(x["wages_m"]) == len(Y) and x["shops_net19"] == b - a and abs(x["shops_since19"] - 100 * (b / a - 1)) < 0.06, x["k"]
        assert abs(x["pay"] / (x["wages_m"][-1] * 1e6 / x["jobs"][-1]) - 1) < 0.001, x["k"]
    p = next(q for q in json.loads(read(ROOT, "agency", "pricebook.json"))["packages"] if q["id"] == "starter")
    assert (t["price"]["setup"], t["price"]["monthly"], t["price"]["first_year"]) == (p["setup"], p["monthly"], p["setup"] + 12 * p["monthly"]), "run tools/hubs/trades_build.py: the price book changed"
    # 4. pages: theme before css, own scene, back link, poster, no web address or unseeded random in the scene, every number slot is filled by the scene
    for h in ("newbiz", "trades"):
        html, js = read(HUB, h + ".html"), read(HUB, f"s_{h}.js")
        assert html.index("theme.js") < html.index("stylesheet") and f"s_{h}.js?v=" in html and 'href="../data.html"' in html
        assert "http" not in js and "Math.random" not in js and not re.search(r"#(?:d4af37|ffd700|c9a227)", js + html, re.I)
        for k in re.findall(r'data-k="(\w+)"', html):
            assert f"put('{k}'" in js, (h, k)
        assert 5_000 < os.path.getsize(os.path.join(HUB, f"poster-{h}.jpg")) < 150_000
        assert os.path.getsize(os.path.join(WEB, "nq", "hubs", h + ".json")) < 200_000
    print("d-newbiz: ok")


if __name__ == "__main__":
    main()
