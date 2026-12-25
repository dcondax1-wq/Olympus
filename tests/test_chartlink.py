"""CHART LINK (engine/chartlink.py, docs/CHART_LIVE_LINK.md): the owner's own NQ price on his phone, over his private link only.

  a. who       the PC itself and his signed-in phone; the Olympus site by its exact name; every other site, Funnel, WiFi, tunnel refused
  b. answers   only the named site is named back; no *, no credentials, no preflight; POST / HEAD / OPTIONS refused; off = 503
  c. reader    recorded trades (fake file) written bit by bit = the bars counted here by hand; touched cells only; repeated and lost answers;
               midnight, a rewritten file, a contract roll, torn lines, junk, a big jump, no file
  d. bars      the child's chart.json goes out as it is; "building" only when there is something to build; market data only
  e. server    the real server.py in a child process: wired in a try, other routes never name the site, POSTs still refused (--fast skips)
  f. load      one phone asking every second on a busy open: under 1% of one core, a few MB (--fast skips)
  g. browser   Chromium: the PC's real QR page read by the phone's camera, the price in the app, the link lost and back, what other pages and
               sites can read: nothing (--fast skips)
    python -X utf8 -m tests.test_chartlink [--fast] [--only=ef]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from engine import chartlink as C, livefp as F, live_site as LS  # noqa: E402

FAST = "--fast" in sys.argv
HOST = "olympus-pc.tail1234.ts.net"
LINK = {"Host": HOST, "X-Forwarded-For": "100.101.102.103", "X-Forwarded-Host": HOST, "X-Forwarded-Proto": "https", "Tailscale-User-Login": "owner@example.com"}
APP = {**LINK, "Origin": C.SITE_ORIGIN, "Sec-Fetch-Site": "cross-site"}
FAILS, N = [], [0]


def check(name, ok, detail=None):
    N[0] += 1
    print(("  ok  " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:400]}"))
    if not ok:
        FAILS.append(name)


def at(y, m, d, hh, mm, ss=0):
    return dt.datetime(y, m, d, hh, mm, ss, tzinfo=F.ET).timestamp()


def trades(t0, n, seed=1, gap=(5, 60), p=21000.0):
    rnd, t, out = random.Random(seed), int(t0 * 1000), []
    for _ in range(n):
        t += rnd.randint(*gap)
        p = p + rnd.choice((-0.25, 0, 0, 0.25))
        b, a = (p - 0.25, p) if rnd.random() < 0.5 else (p, p + 0.25)
        out.append((t, p, rnd.randint(1, 9), b, a))
    return out


def text(rows):
    return "".join("%d,%.2f,%d,%.2f,%.2f\n" % r for r in rows)


class Box:
    def __init__(self, day="2026-12-28"):
        self.d = tempfile.mkdtemp(prefix="chl_")
        os.makedirs(os.path.join(self.d, "le_ticks"))
        self.sym("NQ 03-27")
        self.now = 0.0
        self.day = day
        self.R = C.Reader(self.d, clock=lambda: self.now)

    def sym(self, s):
        with open(os.path.join(self.d, "le_ticks", "instruments.txt"), "w") as fh:
            fh.write("ES 03-27\n" + s + "\n")

    def add(self, rows, day=None, mode="a", raw=None):
        p = os.path.join(self.d, "le_ticks", f"NQ_{day or self.day}.csv")
        new = not os.path.exists(p) or mode == "w"
        with open(p, mode, newline="") as fh:
            fh.write(("t_ms,price,size,bid,ask\n" if new else "") + (raw if raw is not None else text(rows)))

    def ask(self, epoch="", n=0, step=1.0):
        self.now += step
        self.R.look()
        return self.R.answer(epoch, n)


def by_hand(rows, keep=3):
    """the bars counted the plain way: every trade here has a usable quote, so the side is the quote's"""
    out = {}
    for t, p, z, b, a in rows:
        k = t // 1000 // 300 * 300
        x = out.setdefault(k, [k, p, p, p, p, 0, 0, {}])
        x[2], x[3], x[4], x[5] = max(x[2], p), min(x[3], p), p, x[5] + z
        s = 1 if p >= a else -1
        x[6] += s * z
        c = x[7].setdefault(int(p // 2) * 2.0, [0, 0])
        c[0 if s > 0 else 1] += z
    return [v[:7] + [[[c, *v[7][c]] for c in sorted(v[7])]] for _, v in sorted(out.items())][-keep:]


def who():
    ok = [("his phone in the Olympus app", "127.0.0.1", APP), ("his phone on the PC's own page", "127.0.0.1", {**LINK, "Origin": "https://" + HOST, "Sec-Fetch-Site": "same-origin"}),
          ("the PC itself", "127.0.0.1", {"Host": "localhost:8766"}), ("uvicorn's rewritten client", "100.101.102.103", APP)]
    for name, c, h in ok:
        check(f"a. may read: {name}", C.refuse(c, h) is None, C.refuse(c, h))
    bad = [("another site", "127.0.0.1", {**APP, "Origin": "https://evil.example"}), ("another GitHub site", "127.0.0.1", {**APP, "Origin": "https://dcondax1-wq2.github.io"}),
           ("the name with more behind it", "127.0.0.1", {**APP, "Origin": C.SITE_ORIGIN + ".evil.example"}), ("http, not https", "127.0.0.1", {**APP, "Origin": C.SITE_ORIGIN.replace("https", "http")}),
           ("a sandboxed page (null)", "127.0.0.1", {**APP, "Origin": "null"}), ("a cross-site picture or script tag", "127.0.0.1", {**LINK, "Sec-Fetch-Site": "cross-site"}),
           ("Funnel", "127.0.0.1", {**APP, "Tailscale-Funnel-Request": "?1"}), ("the home WiFi", "192.168.1.9", {"Host": "192.168.1.20:8766", "Origin": C.SITE_ORIGIN}),
           ("the WiFi with faked headers", "192.168.1.9", APP), ("an address outside Tailscale", "127.0.0.1", {**APP, "X-Forwarded-For": "8.8.8.8"}),
           ("no Tailscale sign-in", "127.0.0.1", {k: v for k, v in APP.items() if k != "Tailscale-User-Login"}), ("another tunnel", "127.0.0.1", {**APP, "CF-Ray": "x"}),
           ("a renamed page on the PC (DNS rebinding)", "127.0.0.1", {"Host": "evil.example"}), ("the site open on the PC's own browser over localhost, other origin", "127.0.0.1", {"Host": "localhost:8766", "Origin": "https://evil.example"})]
    for name, c, h in bad:
        check(f"a. refused: {name}", bool(C.refuse(c, h)), h)


class Bot:
    bars_tail = [{"time": 1798459200 + 300 * i, "open": 21000.0, "high": 21002.0, "low": 20999.0, "close": 21001.0} for i in range(4)] + [{"time": "x"}]
    account = "SECRET-ACCOUNT"


def answers():
    os.environ[C.ENV] = "1"
    app = FastAPI()
    LS.install(app, live=lambda: {"kind": "le-live"})
    C.install(app, Bot())
    c = TestClient(app, client=("127.0.0.1", 5), base_url="http://127.0.0.1:8766", follow_redirects=False)
    b = Box()
    C.READER, C._S["out"] = b.R, os.path.join(b.d, "out")
    b.now = at(2026, 12, 28, 10, 0)
    b.add(trades(b.now - 30, 300, gap=(5, 60)))
    r = c.get(C.NOW_PATH, headers=APP)
    h = {k.lower(): v for k, v in r.headers.items()}
    check("b. the app gets the price; the answer names exactly the Olympus site", r.status_code == 200 and r.json()["ok"] and h.get("access-control-allow-origin") == C.SITE_ORIGIN and "origin" in h["vary"].lower(), (r.text, h))
    check("b. never *, never credentials, never stored, no cookie", "access-control-allow-credentials" not in h and "*" not in str(h.get("access-control-allow-origin")) and h["cache-control"] == "no-store" and "set-cookie" not in h, h)
    r = c.get(C.NOW_PATH, headers={**APP, "Origin": "https://evil.example"})
    check("b. another site: 403, no price, not named", r.status_code == 403 and "last" not in r.json() and "access-control-allow-origin" not in r.headers, r.text)
    r = c.get(C.NOW_PATH, headers={**APP, "Tailscale-Funnel-Request": "?1"})
    check("b. Funnel: 403 before the route", r.status_code == 403 and "private" in r.text, r.text)
    for m in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"):
        for p in (C.NOW_PATH, C.BARS_PATH):
            r = c.request(m, p, headers={**APP, "Access-Control-Request-Method": "POST"})
            check(f"b. {m} {p}: refused, the site not named", r.status_code in (403, 405) and "access-control-allow-origin" not in r.headers, r.status_code)
    r = c.get("/api/site/live.json", headers=APP)
    check("b. every other route: as today, never names the site", "access-control-allow-origin" not in r.headers, r.headers)
    for q in ("?epoch=../../etc/passwd&n=-5", "?n=99999999999999999999", "?n=abc", "?epoch=" + "x" * 5000):
        r = c.get(C.NOW_PATH + q, headers=APP)
        check(f"b. junk in the question is harmless: {q[:30]}", r.status_code == 200 and r.json()["ok"], r.text)
    r = c.get(C.BARS_PATH, headers=APP)
    j = r.json()
    check("d. bars: the bot's own bars, prices only; a build is started when the recorder has a file", j["ok"] and len(j["bars"]) == 4 and all(len(x) == 5 for x in j["bars"]) and j["fp"]["rows"] == [], j)
    allk = set(re.findall(r'"([A-Za-z_]+)":', r.text + c.get(C.NOW_PATH, headers=APP).text))
    check("d. market data only: exactly these names in the answers, no account", allk <= {"ok", "v", "epoch", "n", "sym", "last", "last_ms", "behind", "server_ms", "bars", "building", "fp", "rows", "day", "crc"} and "SECRET" not in r.text, allk)
    os.environ[C.ENV] = "0"
    r = c.get(C.NOW_PATH, headers=APP)
    check("b. off: 503 with a plain reason, still named (the app can say what to do)", r.status_code == 503 and "LIVE_LINK" in r.text and r.headers.get("access-control-allow-origin") == C.SITE_ORIGIN, r.text)
    os.environ.pop(C.ENV)
    old = os.environ.get("OLYMPUS_HOME")
    os.environ["OLYMPUS_HOME"] = b.d
    check("b. off by default: no file, no link", not C.enabled())
    for body, want in (('{"enabled": true}', True), ("\ufeff" + '{"enabled": true}', True), ('{"enabled": false}', False), ('{"enabled": "yes"}', False), ("junk", False), ("[]", False)):
        with open(C.cfg_path(), "w", encoding="utf-8") as fh:
            fh.write(body)
        check(f"b. the switch file {body!r}: {want}", C.enabled() is want)
    os.environ.pop("OLYMPUS_HOME") if old is None else os.environ.__setitem__("OLYMPUS_HOME", old)


def strip_cells(bars):
    return [x[:7] for x in bars]


def reader():
    b = Box()
    t0 = at(2026, 12, 28, 9, 40)
    rows = trades(t0, 12000, seed=3, gap=(20, 200))                       # ~22 minutes
    b.now = rows[-1][0] / 1000 + 1
    b.add(rows)
    a = b.ask()
    check("c. the first ask: the last 3 bars = counted by hand, every cell", a["bars"] == by_hand(rows), (a["bars"][-1][:7], by_hand(rows)[-1][:7]))
    check("c. ... read from the start of the first of them, not the whole day", 0 < b.R.first and a["last"] == rows[-1][1] and a["last_ms"] == rows[-1][0] and a["sym"] == "NQ 03-27", a["last"])
    # bit by bit, torn lines, a client that keeps totals
    more = trades(rows[-1][0] / 1000, 9000, seed=4, gap=(20, 200), p=rows[-1][1])
    raw, i, rnd = text(more), 0, random.Random(5)
    have = {x[0]: (x[:7], {c[0]: c for c in x[7]}) for x in a["bars"]}
    ep, n, sizes = a["epoch"], a["n"], []
    while i < len(raw):
        k = rnd.randint(1, 3000)
        b.add([], raw=raw[i:i + k])
        i += k
        b.now = max(b.now, more[-1][0] / 1000)                              # (a trade more than 10 minutes ahead of the clock is junk)
        q = b.ask(ep, n)
        if rnd.random() < 0.2:
            continue                                                       # this answer never reached the phone
        sizes.append(sum(len(x[7]) for x in q["bars"]))
        for x in q["bars"]:
            cells = have.get(x[0], (None, {}))[1]
            cells.update({c[0]: c for c in x[7]})
            have[x[0]] = (x[:7], cells)
        n = q["n"]
    q = b.ask(ep, n)
    for x in q["bars"]:
        have[x[0]][1].update({c[0]: c for c in x[7]})
        have[x[0]] = (x[:7], have[x[0]][1])
    want = by_hand(rows + more, 99)
    got = [have[w[0]][0] + [[have[w[0]][1][c] for c in sorted(have[w[0]][1])]] for w in want if w[0] in have]
    check("c. written bit by bit, torn lines, lost answers: the phone's totals = counted by hand, every bar and cell", got == [w for w in want if w[0] in have] and len(got) >= 5, len(got))
    check("c. a light answer carries only the cells that traded", sorted(sizes)[len(sizes) // 2] < 40 and b.ask(ep, q["n"])["bars"][-1][7] == [], sorted(sizes)[len(sizes) // 2])
    check("c. a wrong epoch gets everything again", sum(len(x[7]) for x in b.ask("old", 10 ** 6)["bars"]) == sum(len(x[7]) for x in by_hand(rows + more)))
    off = b.R.off
    b.R.at = b.now
    b.R.look()
    check("c. two asks in the same second share one read", b.R.off == off)
    b.add([], raw="junk,line\n,,,\n1,2,3\n%d,21000.13,5,0,0\n%d,21000.25,5,0,0\n" % (b.now * 1000, (b.now + 9000) * 1000))
    m = b.R.n
    b.ask()
    check("c. junk, a price off the grid, a time in the future: never counted", b.R.n == m)
    for i, bad in enumerate(("%d,nan,5,0,0", "%d,inf,5,0,0", "%d,-inf,5,0,0", "%d,21000.25,inf,0,0", "%d,21000.25,nan,0,0", "inf,21000.25,5,0,0", "nan,21000.25,5,0,0", "%d,21000.25,5,nan,inf", "%d,1e400,1e400,0,0")):
        line = bad % (b.now * 1000) if "%" in bad else bad
        good = (int(b.now * 1000), 21000.25, 1, 21000.0, 21000.25)
        b.add([], raw=line + "\n" + text([good]))
        try:
            q = b.ask(ep, n)
        except Exception as e:  # noqa: BLE001
            q = {"n": e.__class__.__name__}
        m += 1
        check(f"c. a {line.split(',', 1)[1] if line[0].isdigit() else line} line is skipped, the next trade counts, the answer is plain JSON", q["n"] == m and json.dumps(q, allow_nan=False), q["n"])
        b.R.off, b.R.n, m = os.path.getsize(b.R.path), m, m
    b.sym("NQ 06-27")
    q = b.ask(ep, n)
    check("c. the contract rolls: no price until the new contract trades", q["ok"] is False, q)
    new = trades(b.now, 200, seed=11, p=21300.0)
    b.add(new)
    b.now = new[-1][0] / 1000
    q = b.ask(ep, n)
    check("c. ... then a new epoch, the new name, only the new trades", q["epoch"] != ep and q["sym"] == "NQ 06-27" and q["bars"] == by_hand(new), q)
    ep = q["epoch"]
    b.add(rows[:50], mode="w")
    b.now = rows[50][0] / 1000
    q = b.ask(ep, 5)
    check("c. the file was rewritten: a new epoch, only the new trades", q["epoch"] != ep and strip_cells(q["bars"]) == strip_cells(by_hand(rows[:50])), q)
    # midnight
    b = Box()
    y = trades(at(2026, 12, 28, 23, 56), 3000, seed=6, gap=(20, 300))
    old, new = [r for r in y if r[0] < at(2026, 12, 29, 0, 0) * 1000], [r for r in y if r[0] >= at(2026, 12, 29, 0, 0) * 1000]
    b.add(old[:-20])
    b.now = old[-20][0] / 1000
    q = b.ask()
    b.add(old[-20:])
    b.add(new, day="2026-12-29")
    b.now = new[-1][0] / 1000
    b.ask(); b.ask()
    q2 = b.ask(q["epoch"], 0)
    check("c. midnight: the last trades of the old file, then the new file, no break", old and new and q2["epoch"] == q["epoch"] and q2["bars"] == by_hand(y), (strip_cells(q2["bars"]), strip_cells(by_hand(y))))
    # nobody looked for hours
    b = Box()
    big = trades(at(2026, 12, 28, 9, 30), 200000, seed=7, gap=(1, 60))
    b.add(big[:5000])
    b.now = big[5000][0] / 1000
    b.ask()
    b.add(big[5000:])
    b.now = big[-1][0] / 1000
    t = time.perf_counter()
    q = b.ask()
    ms = (time.perf_counter() - t) * 1000
    while q["behind"]:
        q = b.ask()
    check(f"c. nobody looked for hours: starts again near the end, right, one ask {ms:.0f} ms", q["bars"] == by_hand(big) and ms < 400, ms)
    b = Box()
    b.now = at(2026, 12, 28, 10, 0)
    check("c. no file: said plainly, no number", b.ask() == {"ok": False, "why": "no NQ trade recorded yet"})
    b.now = at(2026, 12, 26, 10, 0)
    b.add(rows := trades(at(2026, 12, 24, 13, 0), 900, seed=8, gap=(50, 300)), day="2026-12-24")
    q = b.ask()
    check("c. the weekend: the last session's file, with its own time", q["last_ms"] == rows[-1][0] and q["bars"] == by_hand(rows))
    b.R.nd = os.path.join(b.d, "gone")
    b.now += 5
    check("c. the folder disappears: the last answer stays with its own time, no error", b.ask()["last_ms"] == rows[-1][0])


def bars():
    b = Box()
    rows = trades(at(2026, 12, 28, 8, 50), 20000, seed=9, gap=(20, 300))
    b.add(rows)
    out = os.path.join(b.d, "out")
    now = rows[-1][0] / 1000
    F.build(b.d, out, now)
    C.READER, C._S["out"], C._S["bot"] = b.R, out, Bot()
    kicked = []
    C._S["spawn"] = lambda: kicked.append(1) or subprocess.Popen([sys.executable, "-c", "pass"])
    j = json.loads(C.bars_body(now))
    check("d. chart.json: every bar of the day (before the open too) = counted by hand", j["fp"]["rows"] == by_hand(rows, 999) and j["building"] is False and not kicked, (len(j["fp"]["rows"]), j["building"]))
    os.utime(os.path.join(out, "chart.json"), (1, 1)); os.utime(os.path.join(out, "fp.json"), (1, 1))
    F._P["proc"] = None
    j = json.loads(C.bars_body(now))
    j2 = json.loads(C.bars_body(now))
    check("d. old: one low-priority child is started, never two", j["building"] and j2["building"] and len(kicked) == 1, kicked)
    # red team 12-25: a damaged chart.json (power cut, half a disk block) with the market closed: nothing newer ever comes from the recorder
    cp, fp = os.path.join(out, "chart.json"), os.path.join(out, "fp.json")

    def child():
        kicked.append(1)
        F.build(b.d, out, now + 2000)
        for x in (cp, fp):
            os.utime(x, (now + 2000, now + 2000))
        return subprocess.Popen([sys.executable, "-c", "pass"])
    C._S["spawn"] = child
    F._P["proc"] = None
    F.build(b.d, out, now)
    whole = open(cp, "rb").read()
    dig = 900 + re.search(rb"\d{4}", whole[900:]).start() + 1
    for name, bad in (("cut off", whole[:len(whole) // 2]), ("zeros in the middle", whole[:900] + b"\0" * 512 + whole[1412:]), ("one digit changed", whole[:dig] + (b"8" if whole[dig:dig + 1] != b"8" else b"7") + whole[dig + 1:]), ("empty", b""), ("junk", b"<html>")):
        with open(cp, "wb") as fh:
            fh.write(bad)
        os.utime(fp, (now, now)); os.utime(cp, (now + 1900, now + 1900))
        F._P["proc"], k = None, len(kicked)
        os.utime(F.tick_file(F.et_day(now), b.d), (now, now))
        try:
            j = json.loads(C.bars_body(now + 2000))
        except ValueError as e:
            j = {"fp": {"rows": str(e)}, "building": None}
        F._P["proc"] = None
        try:
            j2 = json.loads(C.bars_body(now + 2001))
        except ValueError:
            j2 = {"fp": {"rows": None}}
        check(f"d. chart.json {name}, the market closed: never sent, built again, whole at the next ask", j["fp"]["rows"] == [] and j["building"] is True and len(kicked) == k + 1 and j2["fp"]["rows"] == by_hand(rows, 999), (j["fp"]["rows"] if isinstance(j["fp"]["rows"], str) else len(j["fp"]["rows"]), j["building"], len(kicked) - k))
    kicked[:] = [1]
    C._S["bot"].bars_tail = Bot.bars_tail + [{"time": 1798461000, "open": float("nan"), "high": 1.0, "low": 1.0, "close": 1.0}]
    check("d. a bot bar without a number is left out, the answer stays plain JSON", b"NaN" not in C.bars_body(now) and len(json.loads(C.bars_body(now))["bars"]) == 4)
    j = json.loads(C.bars_body(now + 5 * 86400))
    check("d. no file today (the weekend): nothing to build, nothing started", j["building"] is False and len(kicked) == 1, kicked)
    C._S["spawn"] = None
    src = open(os.path.join(ROOT, "engine", "chartlink.py"), encoding="utf-8").read()
    imp = set(re.findall(r"^\s*(?:from|import) ([\w.]+)(?: import (\w+))?", src, re.M))
    check("d. it imports nothing that trades and writes nothing", not {a for a in imp if re.search(r"live$|lit|ninjatrader|second|account", ".".join(a))} and not re.search(r'open\([^)]*"[wa]b?"', src), imp)


CHILD = r"""
import json, os, sys, time, resource
sys.path.insert(0, os.getcwd())
import server
from fastapi.testclient import TestClient
A, S = json.loads(sys.argv[1]), sys.argv[2]
out = {"routes": sorted(r.path for r in server.app.routes if "chartlink" in getattr(r, "path", ""))}
with TestClient(server.app, follow_redirects=False, client=("127.0.0.1", 5), base_url="http://127.0.0.1:8766") as c:
    r = c.get("/api/chartlink/now", headers=A); out["now"] = [r.status_code, r.headers.get("access-control-allow-origin"), len(r.content), r.json().get("ok")]
    out["named"] = [p for p in ("/api/live/state", "/api/health/ping", "/api/site/live.json", "/api/next/ticks/status", "/api/live/footprint", "/site/gate/", "/") if "access-control-allow-origin" in c.get(p, headers=A).headers]
    out["posts"] = [c.post(p, json={}, headers=A).status_code for p in ("/api/live/start", "/api/live/stop", "/api/live/kill", "/api/live/arm", "/api/chartlink/now")]
print("RESULT " + json.dumps(out))
"""


def server():
    b = Box()
    t = time.time()
    b.add(trades(t - 400, 3000, seed=2, gap=(20, 200)), day=F.et_day(t))
    env = {**os.environ, "LE_PREWARM": "0", "OLYMPUS_NT_DIR": b.d, C.ENV: "1"}
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", CHILD, json.dumps(APP), C.SITE_ORIGIN], cwd=ROOT, capture_output=True, text=True, timeout=600, env=env)
    ln = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
    if not ln:
        return check("e. the real server.py loads", False, r.stderr[-900:])
    o = json.loads(ln[7:])
    check("e. the real server.py: both routes, the phone gets the price", o["routes"] == sorted([C.BARS_PATH, C.NOW_PATH]) and o["now"][0] == 200 and o["now"][1] == C.SITE_ORIGIN and o["now"][3], o)
    check("e. no other route names the site", o["named"] == [], o["named"])
    check("e. start / stop / kill / arm over the link: still 403", o["posts"][:4] == [403] * 4 and o["posts"][4] in (403, 405), o["posts"])
    src = open(os.path.join(ROOT, "server.py"), encoding="utf-8").read()
    i = src.index("_cl.install(app, BOT)")
    check("e. wired in its own try, before the static mount: a failure never stops the server", "try:" in src[i - 120:i] and "except Exception as _cl_err" in src[i:i + 80] and i < src.index('app.mount("/", _static'))


LOAD = r"""
import json, os, sys, threading, time, resource, urllib.request
sys.path.insert(0, os.getcwd())
import server, uvicorn
from engine import chartlink as C
A, port = json.loads(sys.argv[1]), int(sys.argv[2])
s = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="error"))
threading.Thread(target=s.run, daemon=True).start()
while not s.started: time.sleep(0.1)
def rss(): return int(next(l for l in open("/proc/self/status") if l.startswith("VmRSS")).split()[1]) / 1024
def cpu(): return time.process_time()
time.sleep(3); m0 = rss(); c0 = cpu(); time.sleep(20); idle = (cpu() - c0) / 20
print("READY %f %f" % (idle, m0), flush=True); sys.stdin.readline()
c0 = cpu(); t0 = time.time(); sys.stdin.readline()
print("DONE " + json.dumps({"cpu": (cpu() - c0) / (time.time() - t0), "idle": idle, "mb": rss() - m0}), flush=True); os._exit(0)
"""


def browser():
    """the whole way in Chromium: the site, the real server.py behind a made tailscale serve, the QR page, the camera"""
    import shutil
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode or not shutil.which("openssl"):
        return print("[SKIP] g. node, playwright or openssl not found")
    b, port, t = Box(), 18767, time.time()
    day = F.et_day(t)
    b.add(trades(t - 900, 9000, seed=2, gap=(20, 180)), day=day)
    qrp = os.path.join(b.d, "pair.html")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "chart_pair.py"), "--url", f"https://{HOST}:8444", "--out", qrp], check=True, stdout=subprocess.DEVNULL)
    env = {**os.environ, "LE_PREWARM": "0", "OLYMPUS_NT_DIR": b.d, C.ENV: "1"}
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", LOAD.replace("time.sleep(20); idle = (cpu() - c0) / 20", "idle = 0"), "{}", str(port)], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
    try:
        for ln in p.stdout:
            if ln.startswith("READY"):
                break
        r = subprocess.run([node, os.path.join(ROOT, "tests", "chartlink_browser.js"), str(port), b.d, qrp, os.path.join(b.d, "le_ticks", f"NQ_{day}.csv")], capture_output=True, text=True, timeout=240,
                           env={k: v for k, v in os.environ.items() if "proxy" not in k.lower()})      # every name is this machine: nothing may go out
        print(r.stdout, end="")
        print("      pictures:", b.d)
        check("g. the whole way in a browser", r.returncode == 0, r.stderr[-300:])
    finally:
        p.kill()


def load():
    """the phone is this process; the bot server is the child, so only the server's own CPU is counted"""
    import http.client
    b, port = Box(), 18766
    t = time.time()
    day = F.et_day(t)
    b.add(trades(t - 900, 40000, seed=2, gap=(5, 40)), day=day)
    env = {**os.environ, "LE_PREWARM": "0", "OLYMPUS_NT_DIR": b.d, C.ENV: "1"}
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", LOAD, json.dumps(APP), str(port)], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
    for ln in p.stdout:
        if ln.startswith("READY"):
            break
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    con.request("GET", C.BARS_PATH, headers=APP); first = len(con.getresponse().read())
    p.stdin.write("\n"); p.stdin.flush()
    px, ep, n, size, lag = 21000.0, "", 0, [], []
    for i in range(60):
        s = time.time()
        rows = trades(s - 1, 60, seed=i, gap=(5, 28), p=px)                # a busy open: 60 trades a second
        px = rows[-1][1]
        b.add(rows, day=day)
        q0 = time.perf_counter()
        con.request("GET", f"{C.NOW_PATH}?epoch={ep}&n={n}", headers=APP)
        raw = con.getresponse().read()
        lag.append((time.perf_counter() - q0) * 1000)
        j = json.loads(raw); ep, n = j["epoch"], j["n"]; size.append(len(raw))
        time.sleep(max(0, 1 - (time.time() - s)))
    p.stdin.write("\n"); p.stdin.flush()
    o = json.loads(next(x for x in p.stdout if x.startswith("DONE"))[5:])
    p.wait(20)
    size.sort(); lag.sort()
    extra = (o["cpu"] - o["idle"]) * 100
    print(f"      one phone, every second, 60 trades a second: {extra:.2f}% of one core, {o['mb']:.1f} MB, {size[30]} bytes and {lag[30]:.1f} ms an answer (worst {lag[-1]:.0f} ms), first picture {first} bytes")
    check("f. under 1% of one core", extra < 1.0, o)
    check("f. a few MB", o["mb"] < 12, o)


def main():
    only = next((a[7:] for a in sys.argv if a.startswith("--only=")), "")      # --only=efg: some parts (run them side by side)
    parts = {"a": who, "b": answers, "c": reader, "d": bars, "e": server, "f": load, "g": browser}
    for k in only or ("abcd" if FAST else "abcdefg"):
        parts[k]()
    print(f"\n{N[0] - len(FAILS)}/{N[0]} passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
