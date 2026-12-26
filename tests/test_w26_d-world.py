"""Wave 12-26, lane d-world: the World clock and Overnight hubs. No network, no browser.   python -X utf8 tests/test_w26_d-world.py"""
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings

import numpy as np
import pandas as pd

warnings.simplefilter("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import overnight_build as O       # noqa: E402
import worldclock_build as W      # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "nq", "hubs")
REN = os.path.join(WEB, "renaissance", "hubs")
load = lambda i: json.load(open(os.path.join(HUB, i + ".json"), encoding="utf-8"))
day = pd.Timestamp


def test_every_market_opens_on_its_own_clock():
    at = lambda d, z, m: W.open_slot(day(d), z, m) * 5
    ny = lambda h, m=0: (h * 60 + m + 360) % 1440
    assert at("2026-01-15", "Europe/London", 480) == ny(3) and at("2026-07-15", "Europe/London", 480) == ny(3)
    assert at("2026-03-16", "Europe/London", 480) == ny(4)                 # New York has changed its clocks, London has not yet
    assert at("2026-01-15", "Asia/Tokyo", 540) == ny(19) and at("2026-07-15", "Asia/Tokyo", 540) == ny(20)
    assert at("2026-01-15", "Australia/Sydney", 600) == 0
    assert all(at(d, W.ET, 570) == ny(9, 30) for d in ("2026-01-15", "2026-03-16", "2026-07-15"))


def test_the_page_uses_the_same_clock():
    """the page's own JS (Intl) must agree with zoneinfo on the open of every market, also in the odd weeks"""
    js = open(os.path.join(REN, "s_worldclock.js"), encoding="utf-8").read()
    js = re.sub(r"^import .*$", "", js, flags=re.M).replace("export default HUB;", "").replace("export const", "const").replace("export function", "function")
    days = ["2026-01-15", "2026-03-16", "2026-07-15", "2026-10-27", "2026-12-28"]
    stub = "const THREE={Color:class{},Vector3:class{}},H={},cmeClosed=(d)=>d==='2026-12-25',addDays=(s,k)=>new Date(Date.parse(s+'T00:00:00Z')+k*864e5).toISOString().slice(0,10);\n"
    end = ("\nconst C=%s,out={h:%s.map(d=>C.map(c=>{const h=hours(c,d);return h&&Math.round(h.a)})),now:[['2026-12-26T22:30:00Z'],['2026-12-28T14:30:00Z'],['2026-12-24T23:30:00Z'],['2026-12-28T22:10:00Z']].map(([t])=>{const q=nowSlot(Date.parse(t));"
           "return [q.day,q.s,q.opens&&new Date(q.opens).toISOString()]}),sun:[sun(Date.parse('2026-06-21T12:00:00Z')),sun(Date.parse('2026-12-21T00:00:00Z'))]};console.log(JSON.stringify(out));")
    cs = [{"zone": c[2], "open": c[5], "close": c[6]} for c in W.CITIES]
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "x.mjs")
        open(p, "w", encoding="utf-8").write(stub + js + end % (json.dumps(cs), json.dumps(days)))
        r = json.loads(subprocess.run(["node", p], capture_output=True, text=True, check=True).stdout)
    assert r["h"] == [[W.open_slot(day(d), c[2], c[5]) for c in W.CITIES] for d in days], r["h"]
    assert r["now"][0][0] == "2026-12-28" and r["now"][0][2] == "2026-12-27T23:00:00.000Z"      # Saturday: rests until Sunday 6 PM
    assert r["now"][1] == ["2026-12-28", 186, None]                                             # Monday 9:30
    assert r["now"][2][0] == "2026-12-28" and r["now"][2][2]                                    # Christmas Eve, 6:30 PM: closed
    assert r["now"][3][0] == "2026-12-29" and r["now"][3][2] == "2026-12-28T23:00:00.000Z"      # the 5 PM break
    a, b = r["sun"]
    assert abs(a["lat"] - 23.4) < 0.2 and abs(a["lon"]) < 1.5 and abs(b["lat"] + 23.4) < 0.2 and abs(abs(b["lon"]) - 180) < 2


def page_states(asks):
    """what the page's own JS says a market does: asks = [market id, session day, New York time 'HH:MM'], cities straight from the published file"""
    js = open(os.path.join(REN, "s_worldclock.js"), encoding="utf-8").read()
    js = re.sub(r"^import .*$", "", js, flags=re.M).replace("export default HUB;", "").replace("export const", "const").replace("export function", "function")
    stub = "const THREE={Color:class{},Vector3:class{}},H={},cmeClosed=()=>false,addDays=(s,k)=>new Date(Date.parse(s+'T00:00:00Z')+k*864e5).toISOString().slice(0,10);\n"
    slot = lambda t: ((int(t[:2]) * 60 + int(t[3:]) + 360) % 1440) // 5
    end = "\nconst C=%s;console.log(JSON.stringify(%s.map(([i,d,s])=>state(hours(C.find(c=>c.id===i),d),s))));" % (json.dumps(load("worldclock")["cities"]), json.dumps([[i, d, slot(t)] for i, d, t in asks]))
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "x.mjs")
        open(p, "w", encoding="utf-8").write(stub + js + end)
        return json.loads(subprocess.run(["node", p], capture_output=True, text=True, check=True).stdout)


def test_lunch_breaks():
    d = "2027-01-12"                                                       # winter: Tokyo is 14 hours ahead of New York, Hong Kong and Shanghai 13
    want = [("tyo", "21:25", "open"), ("tyo", "21:30", "lunch"), ("tyo", "22:25", "lunch"), ("tyo", "22:30", "open"),
            ("hkg", "22:55", "open"), ("hkg", "23:00", "lunch"), ("hkg", "23:55", "lunch"), ("hkg", "00:00", "open"),
            ("sha", "22:25", "open"), ("sha", "22:30", "lunch"), ("sha", "23:55", "lunch"), ("sha", "00:00", "open"), ("lon", "07:00", "open")]
    assert page_states([(i, d, t) for i, t, _ in want]) == [w for *_, w in want]


def test_holidays_and_early_closes():
    want = [("lon", "2026-12-28", "06:00", "holiday"), ("fra", "2026-12-28", "06:00", "open"), ("syd", "2026-12-28", "20:00", "holiday"), ("nyc", "2026-12-28", "10:00", "open"),
            ("lon", "2026-12-29", "06:00", "open"), ("tyo", "2027-02-11", "20:00", "holiday"), ("hkg", "2027-02-11", "21:00", "open"), ("sha", "2027-02-11", "21:00", "holiday"),
            ("nyc", "2027-01-18", "10:00", "holiday"), ("bom", "2027-01-26", "00:00", "holiday"),
            ("lon", "2026-12-31", "07:25", "open"), ("lon", "2026-12-31", "07:30", "closed"), ("nyc", "2027-11-26", "12:55", "open"), ("nyc", "2027-11-26", "13:00", "closed"),
            ("hkg", "2026-12-31", "22:55", "open"), ("hkg", "2026-12-31", "00:30", "closed")]
    assert page_states([w[:3] for w in want]) == [w[3] for w in want]
    for i, c in W.calendar()["cities"].items():                            # a weekend date or a half day that is also a holiday would be a copying slip
        assert all(day(x).weekday() < 5 and int(x[:4]) in c["years"] for x in [*c["shut"], *c["half"]]) and not set(c["shut"]) & set(c["half"]), i
        assert len(set(c["shut"])) == len(c["shut"])


def test_the_weeks_when_london_is_four_hours_ahead():
    want = [("lon", "2027-03-10", "03:00", "open"), ("lon", "2027-03-10", "11:30", "closed"),                                    # five hours apart
            ("lon", "2027-03-16", "03:55", "closed"), ("lon", "2027-03-16", "04:00", "open"), ("lon", "2027-03-16", "12:25", "open"), ("lon", "2027-03-16", "12:30", "closed"),   # four
            ("fra", "2027-03-16", "03:55", "closed"), ("fra", "2027-03-16", "04:00", "open"), ("lon", "2027-03-30", "03:00", "open"), ("lon", "2027-03-30", "11:30", "closed")]     # five again
    assert page_states([w[:3] for w in want]) == [w[3] for w in want]


def test_worldclock_file():
    d = load("worldclock")
    assert d["n"] >= 1000 and [len(d["pace"][k]) for k in ("winter", "summer")] == [276, 276] and sum(d["pace_n"].values()) == d["n"]
    assert abs(sum(w["travel"] for w in d["watch"]) - 100) < 0.3 and abs(sum(w["time"] for w in d["watch"]) - 100) < 0.3 and abs(sum(w["biggest"] for w in d["watch"]) - 100) < 0.3
    for c in d["cities"]:
        if "jump" in c:
            assert c["ci"][0] <= c["jump"] <= c["ci"][1]
    for r in d["relay"]:
        assert r["ci"][0] <= r["same"] <= r["ci"][1] and r["n"] > 1000 and 45 < r["base"] < 55


def toy():
    """two sessions by hand: close 100, then a gap up to 104, back to 100 in the second bar after 9:30, high 107, last 105"""
    days = pd.DatetimeIndex([day("2026-05-04") + pd.Timedelta(days=i) for i in range(18)])
    g = {k: np.full((18, W.N5), 100.0) for k in ("open", "high", "low", "close")}
    g["high"][:, 200], g["low"][:, 201] = 105, 95                          # every day a range of 10
    j = 17
    for k in g:
        g[k][j, 100:] = 104
    g["low"][j, 187], g["high"][j, 200], g["low"][j, 201], g["close"][j, 263] = 100, 107, 103, 105
    return days, g


def test_table_by_hand():
    T = O.table(*toy(), set())
    r = {k: float(T[k][-1]) for k in ("gap", "typ", "back", "on", "t", "day")}
    assert r == {"gap": 4.0, "typ": 10.0, "back": 4.0, "on": 3.0, "t": 1.0, "day": 1.0}
    assert "2026-05-21" not in {str(d.date()) for d in O.table(*toy(), {"2026-05-21"})["days"]}      # a contract-change night is no night


def test_overnight_file():
    d = load("overnight")
    N = d["nights"]
    assert d["n"] >= 1000 and all(len(N[k]) == d["n"] for k in "gbotcrk") and len(N["d"]) == len(d["rope"]) == 250
    assert all(len(r) == 44 for r in d["rope"]) and sum(b["n"] for b in d["buckets"]) == d["n"]
    g, b, o, t = (np.array(N[k]) for k in "gbot")
    assert abs(100 * (t >= 0).mean() - d["fill"]) < 0.06 and ((b >= np.abs(g) - 1) | (t < 0)).all()            # closed = went back at least as far as the gap
    assert abs(100 * (o >= np.abs(g)).mean() - d["coin"]) < 1.5
    r = np.array(d["rope"])
    assert np.abs(r[:, 30] - g[-250:]).max() <= 1                                                           # the thread is at the gap at 9:30
    for x in d["buckets"]:
        assert x["ci"][0] <= x["fill"] <= x["ci"][1]
    assert 42 < d["size"]["check"]["middle"] < 58 and d["weekend"]["mon"]["n"] + d["weekend"]["rest"]["n"] == d["n"]
    assert d["fade"]["ci"][0] < d["fade"]["avg"] < d["fade"]["ci"][1]


def test_pages_clean():
    for i in ("worldclock", "overnight"):
        assert os.path.getsize(os.path.join(HUB, i + ".json")) < 200_000
        h = open(os.path.join(REN, i + ".html"), encoding="utf-8").read()
        s = open(os.path.join(REN, "s_%s.js" % i), encoding="utf-8").read()
        assert "theme.js" in h and "data-theme-slot" in h and "http" not in s
        assert not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ)\b|gold", h + s) and "Math.random" not in s
        for k in set(re.findall(r'data-k="(\w+)"', h)):
            assert "put('%s'" % k in s, k
        for k in set(re.findall(r"getElementById\('(\w+)'\)", s)) - {"hubGl"}:
            assert 'id="%s"' % k in h, k
    assert os.path.getsize(os.path.join(REN, "worldland.json")) < 90_000


if __name__ == "__main__":
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
