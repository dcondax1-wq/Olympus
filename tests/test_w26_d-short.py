"""Wave 12-26, lane d-short: the builders of the hubs Short side and Insiders (fixtures only, no network, a few seconds).

    python -X utf8 tests/test_w26_d-short.py
"""
import datetime as dt
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import insiders_build as I  # noqa: E402
from tools.hubs import shortside_build as S  # noqa: E402

RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))


def short():
    txt = "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market\n20261223|QQQ|40.5|1|100|B\n20261223|ZZZ|1|0|2|B\n20261223|NVDA|bad|0|2|B\n20261223|AAPL|3|0|0|B\n"
    check("daily file: share in tenths of a percent, bad and unknown rows dropped", S.parse_daily(txt) == {"QQQ": (405, 100.0)}, S.parse_daily(txt))
    check("Meta was FB before 2022-06-09, META was another fund", S.ticker("FB", "20220301") == "META" and S.ticker("META", "20210712") is None and S.ticker("META", "20230103") == "META")
    check("split: known 10 for 1, flag needed", S.split_of("NFLX", "2025-11-28", "S", 75, 14) == 10 and S.split_of("NFLX", "2025-11-28", "", 75, 14) == 1 and S.split_of("CSCO", "2027-01-15", "S", 410, 100) == 4)
    r = S.ranks([1] * 10 + list(range(300)))
    check("ranks look back only", r[5] is None and r[-1] == 100, r[-1])
    d0 = dt.date(2025, 1, 1)
    days = [d for d in S.weekdays(d0, d0 + dt.timedelta(days=500))]
    clos = {d.isoformat(): 100.0 + i for i, d in enumerate(days)}
    f = S.follow([d.isoformat() for d in days], [(i * 7) % 101 for i in range(len(days))], clos)
    check("follow: counts, base rate, luck number", f["spans"]["5"]["all"]["n"] == len(days) - 5 and f["spans"]["5"]["high"]["up"] == 100 and 0 < f["spans"]["5"]["high"]["luck"] <= 1, f)

    def fetch(url):
        d = re.search(r"(\d{8})", url).group(1)
        if "biweekly" in url:
            return None if d.endswith("31") else ("\n".join(["symbolCode|currentShortPositionQuantity|previousShortPositionQuantity|stockSplitFlag|averageDailyVolumeQuantity|settlementDate"]
                                                          + [f"{t}|2000000|1000000||1000000|{d[:4]}-{d[4:6]}-{d[6:]}" for t in S.TICKS])).encode()
        return "\n".join(["Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market"] + [f"{d}|{t}|{40 + int(d[-1])}|0|100|B" for t in S.TICKS]).encode()
    st = {"d": {}, "v": {}, "o": {}}
    n = S.refresh(st, dt.date(2026, 12, 25), False, fetch)
    check("nightly asks for 3 weeks only", 14 <= n <= 25, n)
    for d in S.weekdays(dt.date(2026, 9, 1), dt.date(2026, 12, 3)):
        st["d"][d.isoformat()] = {t: 450 for t in S.TICKS}
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "x", "s.json")
        S.write(p, S.build(st, clos, "2026-12-25T00:00Z"))
        back = S.load(p)
        check("the file is its own memory", back["d"] == {k: st["d"][k] for k in back["d"]} and len(back["d"]) == len(st["d"]) and back["o"].keys() == st["o"].keys())
        before = open(p).read()
        check("offline rebuild keeps every day", S.main(["--offline", "--out", p]) == 0 and json.load(open(p))["days"] == json.loads(before)["days"])


def inside():
    nv, meta = "0001045810", "0001326801"

    def hit(a, form, day, ciks):
        return {"_source": {"adsh": a, "form": form, "file_date": day, "ciks": ciks}}
    f4 = [hit("a", "4", "2026-12-10", ["0000000011", nv]), hit("b", "4", "2026-12-11", ["0000000012", nv]), hit("c", "4", "2026-12-12", ["0000000013", meta]),
          hit("own", "4", "2026-12-12", [nv, "0000099999"]), hit("am", "4/A", "2026-12-12", ["0000000011", nv]), hit("buy", "4", "2026-12-14", ["0000000014", meta])]
    f144 = [hit("n", "144", "2026-12-09", [nv, "0000000012"])]

    def fetch(url):
        from urllib.parse import parse_qs, urlparse
        q = parse_qs(urlparse(url).query)
        w = q.get("q", [""])[0]
        rows = f144 if q["forms"] == ["144"] else f4 if not w else [f4[0]] if "sold" in w else [f4[5]] if w == I.BUY_Q else [f4[0]] if "10b5" in w else []
        return {"hits": {"total": {"value": len(rows)}, "hits": rows}}
    st = {"f": [], "b": [], "m": {}, "ds": {}}
    I.refresh(st, dt.date(2026, 12, 1), dt.date(2026, 12, 26), fetch, 0)
    k = {(r[0], r[1]): r[2] for r in st["f"]}
    check("sale by its words, by its notice; purchase; the rest grey", k.get(("2026-12-10", "NVDA")) == "s" and k.get(("2026-12-11", "NVDA")) == "s" and k.get(("2026-12-12", "META")) == "o" and k.get(("2026-12-14", "META")) == "b", k)
    check("a company that owns another stock, and corrections, are left out", len([r for r in st["f"] if r[2] != "n"]) == 4)
    n = len(st["f"])
    I.refresh(st, dt.date(2026, 12, 1), dt.date(2026, 12, 26), fetch, 0)
    check("reading the same days twice counts once", len(st["f"]) == n)
    st["f"].insert(0, ["2024-01-05", "NVDA", "s", 0, "x", 0])
    d = I.build(st, {}, dt.date(2026, 12, 26), "x")
    check("old filings live on as counts", d["table"]["NVDA"]["s"][0] == 1 and d["year"]["NVDA"]["s"] == 2 and d["mem"]["ds"] == {"2024-01-05": 1}, d["table"]["NVDA"])
    check("people are hashes, never names or ids", all(re.fullmatch(r"[0-9a-f]{6}", r[4]) for r in d["f"] if r[4] != "x") and "0000000011" not in json.dumps(d))


def files():
    for i in ("shortside", "insiders"):
        p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", i + ".json")
        if not os.path.exists(p):
            check(i + ".json is there", False)
            continue
        j = json.load(open(p, encoding="utf-8"))
        check(i + ".json: id, source, under 200 KB", j["id"] == i and "source" in j and os.path.getsize(p) < 200_000, os.path.getsize(p))
        html = open(os.path.join(ROOT, "tools", "web_public", "renaissance", "hubs", i + ".html"), encoding="utf-8").read()
        check(i + ".html: source, cannot tell, theme switch", "skSrc" in html and "cannot tell" in html and "theme.js" in html)
    j = json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "shortside.json"), encoding="utf-8"))
    big = [round(sum(j["r"][t][-1] for t in S.BIG) / len(S.BIG))]
    check("the big iceberg is the plain average of the 15 names", big[0] == j["big"][-1], (big, j["big"][-1]))


short()
inside()
files()
print(sum(RES), "of", len(RES), "passed")
sys.exit(0 if all(RES) else 1)
