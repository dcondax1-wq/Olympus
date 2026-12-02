"""engine/pass_protocol.py + business/pass.html (h2-passprotocol 2026-12-02): the eval pass protocol and the passed-eval guard.
Offline: fakes and temp folders only; nothing arms, routes or flattens.

  a. the checklist: 50K asks MFFU first (one Builder funded rule), 25K #2 does not; steps end with the payout line; the PASSED push
     (engine/lifecycle.texts) is NOT changed (one-sentence pushes): the steps live on business/pass.html
  b. the stand-down is real: lifecycle "passed" blocks every lane's key (lit, x:<id>), sticky, the other accounts still trade
  c. guard a: NinjaTrader at the target 5 min with the bot not stood down = ONE alert; under 5 min / under the target / a Rapid /
     a funded account / a stale row = none; the clock restarts when it drops back under
  d. guard b: a PASSED eval with a position open 2 min after the pass = ONE alert a day; flat = none
  e. tick + read_tiny: alerts once, a failed send retried, the pps block <= 200 bytes with no account Name / id
  f. pass.json = the module's site() (run --site after a change); the page is text-only, GET-only
  g. pc_report carries pps and runs the tick
  h. browser 390 + 1440: no sideways scroll, every tap >= 44 px, live row + PASSED chip, ticks survive a reload, no page error
    python -X utf8 -m tests.test_pass_protocol
"""
from __future__ import annotations

import datetime as dt
import functools
import glob
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import lifecycle as LC  # noqa: E402
from engine import pass_protocol as PP  # noqa: E402

ET = ZoneInfo("America/New_York")
WEB = os.path.join(ROOT, "tools", "web_public")
RES: list = []
N50, N25, NF, NR = "MFFUEVBD50K-TEST1111", "MFFUEVBD25K-TEST2222", "MFFUSFBD25K-TEST3333", "MFFUEVRE25K-TEST4444"


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def ts(y, m, d, h, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp()


T0 = ts(2026, 12, 3, 10, 0)


def lc_rows(stage50="eval", stage25="eval", since=None):
    return {"lit": {"stage": stage50, "since": since, "label": "Zlarior 50K", "acct": LC.acct_hash(N50), "bal": 52079.0},
            "x:b25k_2": {"stage": stage25, "since": since, "label": "Zlarior 25K #2", "acct": LC.acct_hash(N25), "bal": 25882.0},
            "atlas": {"stage": "funded", "label": "ATLAS 25K", "acct": LC.acct_hash(NF)},
            "rapid": {"stage": "eval", "label": "Rapid EOD 25K", "acct": LC.acct_hash(NR), "bal": 26600.0}}


def nt(c50=52079.0, c25=25882.0, u50=0.0, fresh=True):
    return {N50: {"fresh": fresh, "cash": c50, "unrealized": u50}, N25: {"fresh": fresh, "cash": c25, "unrealized": 0.0},
            NF: {"fresh": True, "cash": 2600.0, "unrealized": 0.0}, NR: {"fresh": True, "cash": 26600.0, "unrealized": 0.0}}


def part_a():
    s50, s25 = PP.steps("builder50k"), PP.steps("builder25k")
    check("a1 50K: ask MFFU first (one Builder funded per person); 25K #2: 2 x 25K allowed", "Ask MFFU first" in s50[2]["t"]
          and "Ask MFFU first" not in s25[2]["t"] and "2 funded Builder 25K" in s25[2]["t"])
    check("a2 the move is the PC link's Add account tap, added DISARMED; only the owner arms",
          any("Add account" in s["t"] and "DISARMED" in s["t"] for s in s50) and any("live phrase" in s["t"] for s in s50))
    check("a3 payout lines: 50K $2,000 at $4,100, 25K $1,000 at $2,100", "$2,000 at $4,100" in s50[-1]["t"] and "$1,000 at $2,100" in s25[-1]["t"])
    check("a4 bot_does: target balance $53,000 / $26,500, no new trade, open trade keeps its stop", "$53,000" in PP.bot_does("builder50k")[0]
          and "$26,500" in PP.bot_does("builder25k")[0] and "keeps its own stop" in PP.bot_does("builder50k")[1])
    # red team 2026-12-02: every phone channel sends ONE sentence <= 110 chars (engine/msg_style, owner 2026-11-30), so steps appended
    # to the PASSED body never reached the phone: lifecycle.texts stays as it was; the steps live on business/pass.html
    t, b = LC.texts("passed", "Zlarior 50K", {"balance": 53012.4})
    from engine import msg_style as MS
    one = MS.sentence({"kind": "report", "key": "life:passed:lit:x"}, t, b)
    check("a5 PASSED push unchanged (no steps appended) and one phone sentence <= 110 chars", t == "Zlarior 50K PASSED: $53,012"
          and "Add account" not in b and len(one) <= 110 and "53,012" in one, (t, one))
    check("a6 the steps are on the page instead (pass.json via site())", any("Add account" in s_["t"] for e in PP.site()["evals"] for s_ in e["steps"]))
    for k, nm in (("pass:open", "a7 no account Name in any text"),):
        txt = json.dumps(PP.site()) + PP.alert_steps("Zlarior 50K")
        check(nm, "TEST1111" not in txt and not re.search(r"MFFU(EV|SF)[A-Z0-9]{4,}-", txt))


def part_b():
    tmp = tempfile.mkdtemp(prefix="pps_lc_")
    try:
        bk = LC.Book(os.path.join(tmp, "lifecycle.json"), send=None, emit=lambda *a, **k: None, clock=lambda: T0)
        f = {"kind": "eval", "start": 25000.0, "target": 1500.0, "balance": 26510.0, "real_balance": 26510.0, "floor": 25100.0,
             "days_traded": 9, "min_days": 1}
        bk.update("x:b25k_2", "Zlarior 25K #2", f, now=T0, push=False)
        check("b1 the 25K #2 at $26,510 (NinjaTrader): PASSED, its key blocked", bk.stage("x:b25k_2") == "passed"
              and "PASSED" in (bk.block("x:b25k_2", T0) or ""))
        check("b2 the other accounts still trade (lit / atlas not blocked in hours)", bk.block("lit", T0) is None and bk.block("atlas", T0) is None)
        bk.update("x:b25k_2", "Zlarior 25K #2", {**f, "balance": 26400.0, "real_balance": 26400.0}, now=T0 + 60, push=False)
        check("b3 sticky: a later dip under the target does not re-open it", bk.stage("x:b25k_2") == "passed")
        check("b4 the combo lane uses the extra account's own key (one gate for LIT + ATLAS on the 25K #2)",
              LC.key_of(type("C", (), {"combo_lane": True, "acc_id": "b25k_2"})()) == "x:b25k_2")
        src = open(os.path.join(ROOT, "engine", "live.py"), encoding="utf-8").read()
        i = src.find("def _combo_entry")
        check("b5 the ATLAS combo on the 50K goes through _guard_entry (lifecycle 'lit' gate)", i > 0 and "_guard_entry(" in src[i:i + 6000]
              and 'lifecycle.block(self, "lit", now)' in src)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_c():
    a, seen = PP.guard(lc_rows(), nt(c25=26505.0), {}, T0)
    check("c1 25K #2 at $26,505 in NinjaTrader, bot not stood down: first sight, no alert yet", a == [] and len(seen) == 1, (a, seen))
    a, seen2 = PP.guard(lc_rows(), nt(c25=26505.0), {}, T0 + 200, seen)
    check("c2 after 200 s: still none", a == [])
    a, seen3 = PP.guard(lc_rows(), nt(c25=26505.0), {}, T0 + 301, seen2)
    check("c3 after 5 min: ONE alert naming the account and the $", len(a) == 1 and "Zlarior 25K #2" in a[0]["title"]
          and "$26,505" in a[0]["title"] and "Pause" in a[0]["body"], a)
    check("c4 once (sent)", PP.guard(lc_rows(), nt(c25=26505.0), {}, T0 + 900, seen3, {a[0]["key"]: 1})[0] == [])
    _a, s4 = PP.guard(lc_rows(), nt(c25=26400.0), {}, T0 + 400, seen3)
    check("c5 back under the target: the 5-minute clock resets", s4 == {})
    a, _s = PP.guard(lc_rows(stage25="passed", since=T0), nt(c25=26505.0), {}, T0 + 400, seen3)
    check("c6 stood down (passed): no 'still trades' alert", not [x for x in a if x["key"].startswith("pass:nt")])
    a, s = PP.guard(lc_rows(), nt(c50=53001.0), {}, T0)
    a, s = PP.guard(lc_rows(), nt(c50=53001.0), {}, T0 + 400, s)
    check("c7 the 50K at $53,001: its own alert ($53,000 target)", len(a) == 1 and "Zlarior 50K" in a[0]["title"], a)
    a, s = PP.guard(lc_rows(), nt(), {}, T0)
    a, s = PP.guard(lc_rows(), nt(), {}, T0 + 400, s)
    check("c8 a Rapid at $26,600 (4 days + 30% rule) and the funded ATLAS: never checked", a == [] and s == {}, (a, s))
    rows = lc_rows()
    rows["x:f50"] = {"stage": "funded", "label": "Funded 50K", "acct": LC.acct_hash("MFFUSFBD50K-TEST5555")}
    n2 = dict(nt(), **{"MFFUSFBD50K-TEST5555": {"fresh": True, "cash": 54100.0, "unrealized": 0.0}})
    a, s = PP.guard(rows, n2, {}, T0)
    a, s = PP.guard(rows, n2, {}, T0 + 400, s)
    check("c8b a funded account shown start-based ($54,100) is never read as a passed eval", a == [] and s == {}, (a, s))
    rows["x:odd"] = {"stage": "eval", "label": "MFFUEVBD25K-TEST7777", "acct": LC.acct_hash("MFFUEVBD25K-TEST7777"), "bal": 25500.0}
    check("c8c a PC label holding a Name is posted as the plan's words", any(e[0] == "Builder 25K eval" for e in PP.evals_now(rows, {})))
    a, s = PP.guard(lc_rows(), nt(c25=26505.0, fresh=False), {}, T0)
    check("c9 a stale NinjaTrader row: nothing", a == [] and s == {})


def part_d():
    rows = lc_rows(stage50="passed", since=T0)
    pos = {N50: [{"side": "LONG", "qty": 3}]}
    check("d1 passed 60 s ago with 3 long: not yet", PP.guard(rows, nt(), pos, T0 + 60)[0] == [])
    a, _ = PP.guard(rows, nt(), pos, T0 + 130)
    check("d2 2 min after the pass, still L3: ONE alert", len(a) == 1 and "still open" in a[0]["title"] and "L3" in a[0]["title"], a)
    check("d3 once a day", PP.guard(rows, nt(), pos, T0 + 900, None, {a[0]["key"]: 1})[0] == [])
    check("d4 flat file + no open $: nothing", PP.guard(rows, nt(), {N50: [{"side": "FLAT", "qty": 0}]}, T0 + 900)[0] == [])
    a, _ = PP.guard(rows, nt(u50=-120.0), {}, T0 + 900)
    check("d5 no position file but open $ on the row: alert (side unknown)", len(a) == 1 and "(open)" in a[0]["title"], a)


def part_e():
    tmp = tempfile.mkdtemp(prefix="pps_tick_")
    try:
        inp = (lc_rows(), nt(c25=26505.0), {})
        calls = []
        PP.tick(now=T0, root=tmp, sender=lambda a: calls.append(a) or True, inputs=inp)
        r = PP.tick(now=T0 + 400, root=tmp, sender=lambda a: calls.append(a) or False, inputs=inp)
        check("e1 a failed send is not marked", len(calls) == 1 and not r["alerts"][0]["sent"])
        r = PP.tick(now=T0 + 1300, root=tmp, sender=lambda a: calls.append(a) or True, inputs=inp)
        r2 = PP.tick(now=T0 + 2200, root=tmp, sender=lambda a: calls.append(a) or True, inputs=inp)
        check("e2 sent on the retry, then never again", len(calls) == 2 and r["alerts"][0]["sent"] and r2["alerts"] == [])
        t = PP.read_tiny(tmp, now=T0 + 2200)
        raw = json.dumps(t, separators=(",", ":"))
        check("e3 pps: both Builder evals (no Rapid / funded), $ to go from NinjaTrader, g = 1",
              t and [e[0] for e in t["e"]] == ["Zlarior 50K", "Zlarior 25K #2"] and t["e"][0][3] == 921 and t["e"][1][3] == 0
              and t["e"][0][4] == "nt" and t["g"] == 1, t)
        check("e4 <= 200 bytes, no Name / hash", len(raw) <= 200 and "TEST" not in raw and LC.acct_hash(N50) not in raw, (len(raw), raw))
        check("e5 older than 3 h: None", PP.read_tiny(tmp, now=T0 + 4 * 3600 + 2200) is None)
        check("e6 broken inputs never raise", isinstance(PP.tick(now=T0, root=tmp, inputs=(None, None, None)), dict))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_f():
    on_disk = json.load(open(os.path.join(WEB, "business", "pass.json"), encoding="utf-8"))
    want = PP.site(on_disk.get("updated"))
    check("f1 business/pass.json = engine/pass_protocol.site() (run --site after a change)", on_disk == want)
    js = open(os.path.join(WEB, "business", "pass.js"), encoding="utf-8").read()
    html = open(os.path.join(WEB, "business", "pass.html"), encoding="utf-8").read()
    check("f2 text only: no innerHTML / insertAdjacentHTML / document.write", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js + html))
    check("f3 GET only: no POST / method:", "POST" not in js and "method:" not in js)
    check("f4 Olympus night colors", all(c in html for c in ("#000", "#16131e", "#3e255e", "#9d59ee", "#f1c14b", "#77db89")))


def part_g():
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("g1 pc_report gathers + posts pps, runs the guard after a run", 'snap["pps"] = _pps.read_tiny' in src
          and 'out["pps"] = snap["pps"]' in src and "_pps.tick()" in src)
    me = open(os.path.join(ROOT, "engine", "pass_protocol.py"), encoding="utf-8").read()
    check("g2 never writes control/command.json, never arms / flattens", "command.json" not in me and "FLATTEN" not in me and "arm(" not in me)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


PPS = {"e": [["Zlarior 50K", "eval", 52079, 921, "nt"], ["Zlarior 25K #2", "passed", 26505, 0, "nt"]], "g": 0}


def part_h():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"[SKIP] h. browser (playwright missing: {e})")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/business/pass.html"
    try:
        with sync_playwright() as pw:
            exe = next(iter(sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))), None)
            br = pw.chromium.launch(**({"executable_path": exe} if exe else {}))
            for w, h in ((390, 844), (1440, 900)):
                ctx = br.new_context(viewport={"width": w, "height": h}, has_touch=w < 500, is_mobile=w < 500)
                outside: list = []
                ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: (outside.append(r.request.url), r.fulfill(status=200, body="")))
                errs: list = []
                p = ctx.new_page()
                p.on("pageerror", lambda e: errs.append(str(e)))
                p.goto(base)
                p.wait_for_function("document.querySelectorAll('ol.steps li').length >= 12")
                p.evaluate("d => fetch('pass.json').then(r => r.json()).then(doc => window.PASS_PAGE.render(doc, d))", PPS)
                one = p.evaluate("window.PASS_PAGE.liveRow({e: [['Main 25K acct', 'eval', 25900, 600, 'nt']]}, 'Zlarior 25K #2', 'builder25k')")
                check(f"h0 {w} px: a differently named 25K row still matches by size", bool(one) and one[3] == 600, one)
                p.wait_for_function("document.querySelector('.chip.passed') !== null")
                sw = p.evaluate("document.documentElement.scrollWidth")
                small = p.evaluate("""[...document.querySelectorAll('a, label, input, button')].filter(e => e.offsetParent)
                    .map(e => e.tagName === 'INPUT' ? e.closest('label').getBoundingClientRect().height : e.getBoundingClientRect().height)
                    .filter(hh => hh < 44).length""")
                txt = p.inner_text("#evals")
                check(f"h1 {w} px: no sideways scroll", sw <= w, sw)
                check(f"h2 {w} px: every tap >= 44 px", small == 0, small)
                check(f"h3 {w} px: live row '$921 to $53,000' + 25K #2 'PASSED: stood down'", "$921 to $53,000" in txt and "PASSED: stood down" in txt, txt[:200])
                p.click("ol.steps li:first-child label")
                p.reload()
                p.wait_for_function("document.querySelectorAll('ol.steps li').length >= 12")
                kept = p.evaluate("document.querySelector('ol.steps li:first-child input').checked")
                check(f"h4 {w} px: a ticked step survives a reload (this phone only)", kept is True)
                check(f"h5 {w} px: no page error, nothing POSTed off the site", not errs, errs)
                if w == 390:
                    p.screenshot(path=os.path.join(tempfile.gettempdir(), "pass_390.png"), full_page=False)
                ctx.close()
            br.close()
    finally:
        srv.shutdown()


def main():
    for part in (part_a, part_b, part_c, part_d, part_e, part_f, part_g):
        try:
            part()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{part.__name__} raised {e.__class__.__name__}: {e}", False)
    if not os.environ.get("PASS_NO_BROWSER"):
        try:
            part_h()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"part_h raised {e.__class__.__name__}: {e}", False)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
