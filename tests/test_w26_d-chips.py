"""Lane d-chips (night-1226): the two data hubs "The chip wafer" and "Racks and wires". No network, a few seconds.

    python -X utf8 tests/test_w26_d-chips.py
"""
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import chips_build as C  # noqa: E402
from tools.hubs import power_build as P  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "renaissance", "hubs")
bad = []


def ok(what, cond):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        bad.append(what)


def fact(tag, rows):
    return {tag: {"units": {"USD": [dict(zip(("start", "end", "val", "filed"), r)) for r in rows]}}}


# ---- the filings reader
g = fact("PaymentsToAcquirePropertyPlantAndEquipment", [
    ("2025-01-01", "2025-03-31", 100, "2025-04-30"), ("2025-01-01", "2025-06-30", 250, "2025-07-30"),
    ("2025-01-01", "2025-09-30", 420, "2025-10-30"), ("2025-01-01", "2025-12-31", 700, "2026-02-10"),
    ("2025-01-01", "2025-03-31", 110, "2026-04-30")])
q = {str(k): v for k, v in C.by_quarter(g, C.SPEND).items()}
ok("year-so-far figures become single quarters, the latest filing wins", q == {"2025-03-31": 110, "2025-06-30": 140, "2025-09-30": 170, "2025-12-31": 280})
two = {**fact("Revenues", [("2025-01-01", "2025-03-31", 90, "2025-04-30")]), **fact(C.SALES[0], [("2025-01-01", "2025-03-31", 80, "2025-04-30")])}
ok("two sales lines for one quarter: the wider one", list(C.by_quarter(two, C.SALES).values()) == [90])
D = C._D
ok("fiscal quarters line up by their middle day", [C.quarter_of(D(d)) for d in ("2026-09-30", "2026-10-25", "2026-11-01", "2026-09-03", "2026-12-03", "2026-01-25")]
   == ["2026 Q3", "2026 Q3", "2026 Q3", "2026 Q3", "2026 Q4", "2025 Q4"])
ok("days of stock, and nothing made up without a cost", C.days_of_stock(50, 91) == 50.0 and C.days_of_stock(50, None) is None and C.days_of_stock(None, 9) is None)
nq = [("2026-01-%02d" % (i + 1), 100.0 + i) for i in range(10)]
ok("NQ afterwards: from the first close on or after the day, only complete windows", C.after(nq, "2026-01-03", 2) == round((104 / 102 - 1) * 100, 2)
   and C.after(nq, "2026-01-09", 2) is None and C.after(nq, "2025-12-01", 2) is None)

# ---- the statistics readers
S = '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>%s</sheetData></worksheet>'
cell = lambda ref, v: '<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, v) if isinstance(v, str) else '<c r="%s"><v>%s</v></c>' % (ref, v)
rows = [["Date", "Office", "Data center", "Power (inc. Gas and Oil)"], ["Oct-26p", 1, 105186, 174120], ["Sep-26r", 1, 97392, 170000], ["Oct-13", 1, 5, 5], ["note", "x", "y", "z"]]
xml = S % "".join("<row>%s</row>" % "".join(cell("ABCD"[i] + str(n + 1), v) for i, v in enumerate(r)) for n, r in enumerate(rows))
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("xl/worksheets/sheet1.xml", xml)
ok("Census sheet: columns found by name, footnotes and old years skipped", P.census(buf.getvalue()) == {"2026-09": [97.39, 170.0], "2026-10": [105.19, 174.12]})
ok("Fed file: the one series, in order", P.g17('"G2211: Electric"\n"G2211"  2026  101.5  102.25\n"G22112"  2026  1  2') == {"2026-01": 101.5, "2026-02": 102.25})
try:
    P.bls(b'{"status":"REQUEST_NOT_PROCESSED","message":["daily threshold"]}')
    ok("a refused price call is an error, not a number", False)
except ValueError:
    ok("a refused price call is an error, not a number", True)
ok("a month is only known two months later", P.known_on("2026-10") == "2026-12-03" and P.known_on("2026-11") == "2027-01-03")

# ---- the files the pages read
for name in ("chips", "power"):
    p = os.path.join(WEB, "nq", "hubs", name + ".json")
    ok("%s.json is under 200 KB" % name, os.path.getsize(p) < 200_000)
c = json.load(open(os.path.join(WEB, "nq", "hubs", "chips.json"), encoding="utf-8"))
ok("ten companies, every ring filled", len(c["firms"]) == 10 and all(len(f["sales"]) == len(c["quarters"]) == C.SHOW and min(f["sales"]) > 0 for f in c["firms"]))
ok("the ten add up to the total", abs(sum(f["sales"][-1] for f in c["firms"]) - c["last"]["sales"]) < 0.2)
ok("no quarter counted before it was filed", all(f_["known"] > "%s-%02d" % (f_["q"][:4], int(f_["q"][-1]) * 3 - 2) for f_ in c["total"]))
w = json.load(open(os.path.join(WEB, "nq", "hubs", "power.json"), encoding="utf-8"))
ok("the last rack only holds months that are out", w["racks"][-1]["n"] <= 6 and w["racks"][0]["k"] == "2014 H1" and w["dc"]["now"] == w["raw"]["build"][w["month"]][0])
for j in (c, w):
    t = [v for k, v in j["nq"].items() if isinstance(v, dict)]
    ok("odds carry their count and a base rate", len(t) == 3 and all(x["n"] >= x["up"] >= 0 for x in t) and j["nq"]["base"]["n"] > 1000)

# ---- redoing the sums from the file gives the same file (what --offline does)
again = C.summarise(c["raw"], C.nq_days(), c["built"])
ok("chips: --offline repeats the same company figures", again["last"] == c["last"] and again["firms"] == c["firms"])
again = P.summarise(w["raw"], C.nq_days(), w["built"])
ok("power: --offline repeats the same figures", again["racks"] == w["racks"] and again["buyers"] == w["buyers"])

# ---- a source that is down keeps its last good part and the old date, and an old date is not hidden
import contextlib, tempfile  # noqa: E401,E402
C.time.sleep = lambda s: None


def down(url, timeout=0):
    raise OSError("HTTP Error 429")


for mod, good in ((C, c), (P, w)):
    tmp = os.path.join(tempfile.mkdtemp(), "x.json")
    C.write(tmp, {**good, "built": "2026-01-02T00:00:00Z"})
    keep, mod.OUT, C.fetch = mod.OUT, tmp, down
    with contextlib.redirect_stdout(io.StringIO()):
        rc = mod.main([])
    got = json.load(open(tmp, encoding="utf-8"))
    ok("%s: every source down keeps the figures and the old date" % os.path.basename(keep), rc == 0 and got["raw"] == good["raw"] and got["asof"] == "2026-01-02" and got["stale"])
    os.remove(tmp)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = mod.main([])
    ok("%s: nothing on file and no network writes nothing" % os.path.basename(keep), rc == 1 and not os.path.exists(tmp))
    mod.OUT = keep

# ---- the pages
for name in ("chips", "power"):
    html = open(os.path.join(HUB, name + ".html"), encoding="utf-8").read()
    js = open(os.path.join(HUB, "s_%s.js" % name), encoding="utf-8").read()
    keys = set(re.findall(r'data-k="(\w+)"', html))
    ok(name + ": every value the script writes has a place on the page", set(re.findall(r"put\('(\w+)'", js)) <= keys)
    ok(name + ": NQ, limits and source are on the page", {"nq", "cant", "src"} <= keys)
    ok(name + ": local files only", not re.search(r"(src|href)=\"https?:", html) and "http" not in js)
    ok(name + ": the files it loads exist", all(os.path.exists(os.path.normpath(os.path.join(HUB, u.split("?")[0]))) for u in re.findall(r'(?:src|href)="([^"#]+)"', html)))
    ok(name + ": no gold, no hidden bot, no bot names", not re.search(r"gold|laurel|serif;|\b(LIT|ATLAS|Zlarior|Rapid)\b", html + js, re.I if False else 0))
    poster = os.path.join(HUB, "poster-%s.jpg" % name)
    ok(name + ": poster is there", os.path.exists(poster) and os.path.getsize(poster) < 150_000)

print("\n%s" % ("ALL OK" if not bad else "%d FAILED: %s" % (len(bad), "; ".join(bad))))
sys.exit(1 if bad else 0)
