"""h5-datahealth (2026-12-02): tools/data_health.py --page -> nq/data_health.json, and the phone page nq/datahealth.html.

    python -X utf8 -m tests.test_datahealth_page          # a. builder on temp data, b. page rules, c. browser 390 + 1440
Temp folders only; the browser part serves a COPY of the json (the tracked file is never rewritten here).
"""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import json
import os
import re
import sys
import tempfile
import threading
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import data_health as DH  # noqa: E402

ET = ZoneInfo("America/New_York")
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:400]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def write_bars(path, sessions, tf_s, drop=(), dup_at=None, price=27000.0, skip_days=()):
    rows = []
    for d in sessions:
        if d.isoformat() in skip_days:
            continue
        a, z = DH._window(d)
        t = a
        while t < z:
            if t not in drop:
                rows.append((t, price, price + 2, price - 2, price + 0.5))
            t += tf_s
    if dup_at is not None:
        rows.insert(dup_at, rows[dup_at])
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("time,open,high,low,close,volume\n")
        for r in rows:
            fh.write(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},10\n")
    return rows


def part_a():
    now = dt.datetime(2026, 12, 2, 9, 0, tzinfo=ET)
    sess = DH.sessions_list(now)
    check("a. 30 closed sessions, last = 12-01, no weekend / Christmas-type closure", len(sess) == 30 and sess[-1].isoformat() == "2026-12-01"
          and all(d.weekday() < 5 for d in sess) and "2026-11-26" in [d.isoformat() for d in sess], [d.isoformat() for d in sess[-5:]])
    a, z = DH._window(dt.date(2026, 11, 30))
    check("a. Monday session opens Sunday 18:00 ET", dt.datetime.fromtimestamp(a, ET).strftime("%a %H:%M") == "Sun 18:00", a)
    a, z = DH._window(dt.date(2026, 11, 27))
    check("a. 11-27 early close 13:15 ET", dt.datetime.fromtimestamp(z, ET).strftime("%H:%M") == "13:15")
    with tempfile.TemporaryDirectory() as td:
        a1, _z1 = DH._window(sess[10])
        write_bars(os.path.join(td, "NQ_5m.csv"), sess, 300, drop={a1 + 300 * k for k in range(20)})
        write_bars(os.path.join(td, "NQ_1m.csv"), sess, 60)
        write_bars(os.path.join(td, "ES_5m.csv"), sess, 300, dup_at=50, skip_days={sess[3].isoformat()})
        with open(os.path.join(td, "VIX_1d.csv"), "w") as fh:
            fh.write("date,open,high,low,close\n" + "".join(f"{d.isoformat()},1,1,1,20\n" for d in sess if d.isoformat() != "2026-11-26"))
        with open(os.path.join(td, "GEX_1d.csv"), "w") as fh:
            fh.write("date,price,dix,gex\n" + "".join(f"{d.isoformat()},1,1,1\n" for d in sess[:-6]))
        with open(os.path.join(td, "tv_mnq_5m_x.csv"), "w") as fh:
            fh.write("time,open\n1,1\n")
        rec = DH.page(now, td)
        f = {r["file"]: r for r in rec["files"]}
        check("a. one-off exports skipped", "tv_mnq_5m_x.csv" not in f, list(f))
        n5 = f["NQ_5m.csv"]
        check("a. NQ 5m: a hole of 20 bars found, amber, current", n5["status"] == "amber" and n5["worst"] and n5["worst"][0][1] == 20
              and n5["behind"] == 0 and n5["dups"] == 0, n5)
        check("a. NQ 1m: clean green", f["NQ_1m.csv"]["status"] == "green" and "clean" in f["NQ_1m.csv"]["say"], f["NQ_1m.csv"])
        es = f["ES_5m.csv"]
        check("a. ES 5m: duplicate -> red, a whole missing session named", es["status"] == "red" and es["dups"] == 1
              and sess[3].isoformat() in es["missing_sessions"], es)
        check("a. VIX: Thanksgiving (cash holiday) is not a gap", f["VIX_1d.csv"]["status"] == "green", f["VIX_1d.csv"])
        check("a. GEX 6 sessions behind -> stale amber", f["GEX_1d.csv"]["stale"] and f["GEX_1d.csv"]["behind"] == 6
              and f["GEX_1d.csv"]["status"] == "amber", f["GEX_1d.csv"])
        cr = {c["what"]: c for c in rec["cross"]}
        x = cr["NQ 5m vs NQ 1m resampled"]
        check("a. 5m vs 1m resampled: same prices -> green, 0 off", x["status"] == "green" and x["off"] == 0 and x["n"] > 7000, x)
        check("a. no pc_live -> grey, says how to get it", cr["NQ 5m vs the PC's chart bars"]["status"] == "grey"
              and "--nightly" in cr["NQ 5m vs the PC's chart bars"]["say"])
        check("a. overall red (a duplicate), red first", rec["status"] == "red" and rec["files"][0]["status"] == "red" and "red" in rec["say"], rec["say"])
        os.makedirs(os.path.join(td, "pc_live"))
        rows = write_bars(os.path.join(td, "pc_live", "NQ_5m.csv"), sess[-3:], 300)
        with open(os.path.join(td, "pc_live", "NQ_5m.csv"), "a") as fh:
            t = rows[-1][0] + 300
            fh.write(f"{t},27000,27002,26998,27010,10\n")         # one newer bar
        lines = open(os.path.join(td, "pc_live", "NQ_5m.csv")).read().splitlines()
        lines[5] = lines[5].rsplit(",", 2)[0] + ",27003,10"   # one close 2.5 pts off
        open(os.path.join(td, "pc_live", "NQ_5m.csv"), "w").write("\n".join(lines) + "\n")
        rec2 = DH.page(now, td)
        y = {c["what"]: c for c in rec2["cross"]}["NQ 5m vs the PC's chart bars"]
        check("a. pc_live compared: 1 close off, 1 bar newer named", y["off"] == 1 and y["ahead"] == 1 and "newer" in y["say"], y)
        import pandas as pd                                   # finder 12-14: old-contract PC bars vs the back-adjusted file
        with open(os.path.join(td, "NQ_rolls.json"), "w") as fh:
            json.dump({"rolls": [{"from": "NQU26", "to": "NQZ26", "switch_t": 1, "gap": 10.0},
                                 {"from": "NQZ26", "to": "NQH27", "switch_t": 2, "gap": 276.75}]}, fh)
        lv = pd.DataFrame({"time": [1, 2, 3], "open": [1.0] * 3, "high": [1.0] * 3, "low": [1.0] * 3, "close": [100.0] * 3,
                           "sym": ["MNQ 12-26", "MNQ 09-26", "MNQ 03-27"]})
        adj, said = DH.on_anchor(lv, td)
        check("a. PC bars lifted by contract: 12-26 +276.75, 09-26 +286.75 (both rolls), 03-27 (anchor) as is",
              list(adj["close"]) == [376.75, 386.75, 100.0] and "MNQ 12-26 +276.75" in said and list(lv["close"]) == [100.0] * 3, (list(adj["close"]), said))
        y2 = {c["what"]: c for c in DH.page(now, td)["cross"]}["NQ 5m vs the PC's chart bars"]
        check("a. numeric 6th column (no contract label) -> nothing lifted", y2["off"] == 1 and "lifted" not in y2["say"], y2)
        out = os.path.join(td, "dh.json")
        DH.write_page(rec2, out)
        blob = open(out, encoding="utf-8").read()
        check("a. json written, no account names / ids", json.loads(blob)["kind"] == "data-health" and not re.search(r"MFFU|Zlarior|\b\d{6,}\b(?!,)", blob.replace(str(rec2["built_t"]), "")), None)
    real = DH.page()
    check("a. real data/: builds, every price file listed", len(real["files"]) >= 13 and real["status"] in ("green", "amber", "red"), [r["file"] for r in real["files"]])
    return real


def part_b():
    js = open(os.path.join(WEB, "nq", "datahealth.js"), encoding="utf-8").read()
    html = open(os.path.join(WEB, "nq", "datahealth.html"), encoding="utf-8").read()
    check("b. textContent only (no innerHTML / insertAdjacentHTML / document.write)", not re.search(r"innerHTML|insertAdjacentHTML|document\.write|outerHTML", js))
    check("b. GET only", "method: \"GET\"" in js and not re.search(r"method:\s*\"(POST|PUT|DELETE)", js))
    check("b. no external script / CDN", not re.search(r"src=\"https?:", html))
    css = open(os.path.join(WEB, "nq", "datahealth.css"), encoding="utf-8").read()
    check("b. NQ Summit colours (2026-12-15): #0f1012, gold, mint; no violet", all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def part_c(real):
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    old = dict(real, built_t=real["built_t"] - 4 * 86400)
    read = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => e.textContent.trim().slice(0, 30));
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        say: document.getElementById('say').textContent, hero: document.getElementById('hero').dataset.s, files: q('#files li').length,
        cross: q('#cross li').length, old: !document.getElementById('old').hidden, chips: q('.chip').map((c) => c.textContent), small,
        text: document.body.innerText }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, data in (("390", 390, 844, real), ("1440", 1440, 900, real), ("old-390", 390, 844, old), ("broken-390", 390, 844, None)):
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not r.url.startswith(base)) else None)
                body = json.dumps(data) if data is not None else None
                pg.route("**/data_health.json*", lambda route, _req=None, body=body: route.fulfill(status=200, content_type="application/json", body=body)
                         if body is not None else route.fulfill(status=404, body="no"))
                pg.goto(base + "/nq/datahealth.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('say').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(300)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, NQ Summit background #0f1012",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"],
              (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no NaN / undefined / account names", not re.search(r"NaN|undefined|MFFU|Zlarior", v["text"]), v["text"][:300])
    for k in ("390", "1440"):
        v = out[k]
        check(f"c. {k}: hero = json status + sentence, every file + 3 cross-checks drawn", v["hero"] == real["status"] and v["say"] == real["say"]
              and v["files"] == len(real["files"]) and v["cross"] == 3 and v["chips"], (v["hero"], v["files"], v["cross"]))
        check(f"c. {k}: no old-data banner on a fresh check", not v["old"])
    check("c. 4-day-old check shows the banner", out["old-390"]["old"])
    check("c. json missing: grey + plain sentence", out["broken-390"]["hero"] == "grey" and "could not be loaded" in out["broken-390"]["say"], out["broken-390"]["say"])


def main() -> int:
    real = part_a()
    part_b()
    if "--no-browser" not in sys.argv:
        part_c(real)
    n, bad = len(RES), RES.count(False)
    print(f"\n{n - bad}/{n} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
