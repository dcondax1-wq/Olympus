"""Wave 12-26 lane d-news: the two news hubs (fedvoice, headlines). No network, a few seconds.
    python -X utf8 tests/test_w26_d-news.py"""
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import fedvoice_build as F  # noqa: E402
from tools.hubs import headlines_build as L  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "renaissance", "hubs")


def load(i):
    p = os.path.join(WEB, "nq", "hubs", i + ".json")
    assert os.path.getsize(p) < 200_000, i + " over 200 KB"
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def words(s):
    c = F.count([s])
    return {F.bare(c["words"][i]): v for i, v in c["marks"]}


def test_tone_words():
    assert words("Inflation remains elevated.") == {"elevated": 1}
    assert words("Job gains have slowed and the unemployment rate has edged up but remains low.") == {"slowed": -1, "low": 1}
    assert words("Uncertainty about the economic outlook remains elevated.") == {}           # says nothing about rates
    assert words("The unemployment rate has increased.") == {"increased": -1}
    assert words("The Committee decided to lower the target range for the federal funds rate.") == {"lower": -1}
    assert words("The Committee anticipates that ongoing increases in the target range will be appropriate.") == {"increases": 1}
    assert F.tone(0, 0) == 0 and F.tone(1, 0) == 33 and F.tone(0, 9) == -82


def test_page_parser():
    pg = ('<div id="article"><p class="releaseTime">For release at 2:00 p.m. EDT <ul><li>Share</li></ul><p>Recent indicators suggest growth.</p>'
          "<p>The Committee decided to maintain the target range for the federal funds rate at 3\u20111/2 to 3\u20113/4 percent.</p>"
          "<p>Voting for the monetary policy action were A. One, Chair; B. Two; and C. Three.</p></div>")
    ps = F.paras(pg)
    assert ps[0] == "Recent indicators suggest growth." and len(ps) == 2                       # the open <p> must not swallow the first paragraph
    assert F.rate(ps) == [3.5, 3.75] and F.vote(pg) == [3, 0]
    assert F.vote("for release by a 9 \u2013 3 vote:") == [9, 3]


def test_fedvoice_file():
    d = load("fedvoice"); rows = F.unpack(d["st"])
    assert d["id"] == "fedvoice" and d["source"] and len(rows) >= 65
    for r in rows:
        assert r["rate"] and r["hot"] == sum(v > 0 for _, v in r["marks"]) and r["tone"] == F.tone(r["hot"], r["cool"]), r["d"]
        assert r["ends"][-1] == len(r["words"])
    by = {r["d"]: r for r in rows}
    assert by["2020-06-10"]["tone"] < -60 and by["2022-11-02"]["tone"] > 60                    # the known extremes of the cycle
    assert by["2022-06-15"]["act"] == 75
    for a, b in zip(rows, rows[1:]):                                                          # added + removed really turn one text into the next
        out, k, new = [], 0, set()
        for x, y in b["add"]:
            new.update(range(x, y))
        kept = [w for i, w in enumerate(b["words"]) if i not in new]
        assert len(kept) + sum(len(t.split()) for _, t in b["rm"]) == len(a["words"]), b["d"]
    t = d["tests"]["nq30"]
    assert t["n"] >= 40 and t["base"]["n"] > 1000


def test_release_days():
    assert L.clean("cpi", ["2024-02-09", "2024-02-13", "2024-03-12", "2024-04-10", "2024-05-15"])[0] == "2024-02-13"
    assert L.clean("jobs", ["2024-01-05", "2024-01-10", "2024-02-02"]) == ["2024-01-05", "2024-02-02"]
    assert L.merge_repo(["2024-01-12", "2024-02-14"], ["2024-02-16"]) == ["2024-01-12", "2024-02-16"]
    assert L.hm("2:00 p.m.") == "14:00" and L.hm("12:15 a.m.") == "00:15" and L.hm("TBD") == ""


def test_loud_uses_only_the_past():
    t0 = dt.datetime(2026, 1, 5, 8, 0, tzinfo=L.ET); T, H, Lo, O, C = [], [], [], [], []
    for d in range(200):
        for k in range(30):
            T.append(int((t0 + dt.timedelta(days=d)).replace(hour=8 + (k * 5) // 60, minute=(k * 5) % 60).timestamp()))
            wide = 100 if d >= 150 else 10
            O.append(1000.0); H.append(1000.0 + wide); Lo.append(1000.0); C.append(1005.0)
    b = {"t": T, "o": O, "h": H, "l": Lo, "c": C, "adj": [0.0] * len(T), "ix": {t: i for i, t in enumerate(T)}}
    day = (t0 + dt.timedelta(days=150)).date()
    while day.weekday() > 4:
        day += dt.timedelta(days=1)
    s = L.Loud(b, {}).score(day, "08:30")
    assert s and s["loud"] >= 9, s                                                            # days after it are wide too: they must not count


def test_headlines_file():
    d = load("headlines")
    assert d["id"] == "headlines" and d["source"] and len(d["events"]) > 800 and len(d["kinds"]) == 17
    seen = {(e["d"], e["t"]) for e in d["events"]}
    assert len(seen) == len(d["events"]), "one dome per minute"
    k = {x["id"]: x for x in d["kinds"]}
    assert k["cpi"]["loud"] > k["claims"]["loud"] > k["homes"]["loud"] and d["base"]["n"] > 2000
    assert all(dt.date.fromisoformat(e["d"]).weekday() < 5 for e in d["events"])
    assert not re.search(r"pc_live|account", json.dumps(d).lower().replace("current-account", ""))


def test_estimate_check_never_looks_ahead():
    ev = [{"k": "a", "loud": 1.0, "pts": 10}] * 8 + [{"k": "a", "loud": 10.0, "pts": 100}]
    assert L.forecast_check(ev) == {"n": 1, "ok": 0, "over": 1, "plain": 0}


def test_points_are_the_last_real_ones():
    j = load("headlines")
    for k in j["kinds"]:
        v = sorted(e["pts"] for e in [e for e in j["events"] if e["k"] == k["id"]][-L.LAST:])
        assert abs(k["now"] - (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2) <= 0.51, k["id"]


def test_fixed_days_are_in():
    d = load("headlines")["dates"]
    assert ["2025-12-05", "10:00", ""] in d["pce"] and sum(r[0][:4] in ("2023", "2024") for r in d["beige"]) == 16
    for rs in d.values():
        assert len({r[0] + r[1] for r in rs}) == len(rs)


def test_pages():
    for i in ("fedvoice", "headlines"):
        with open(os.path.join(HUBS, i + ".html"), encoding="utf-8") as fh:
            h = fh.read()
        for w in ("data-theme-slot", "cannot tell", "Source:", "s_%s.js" % i, "newsvoice.css"):
            assert w in h, (i, w)
        with open(os.path.join(HUBS, "s_%s.js" % i), encoding="utf-8") as fh:
            j = fh.read()
        assert "Math.random" not in j and "innerHTML" not in j                                 # same picture every time; feed text only as text


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
