"""Leak ledger card on the Trading page (e5-leakcard 2026-12-02): trading/leakcard.js view() + draw() reading ./leaks.json
(tools/leak_ledger.py). Node (pure view, junk never throws) + static (textContent only, GET only, Olympus colours) + Playwright 390 / 1440
(the week's line + since-live net shown, no sideways scroll, no file -> says so plainly).

  python -X utf8 -m tests.test_leak_card        # ~20 s with the browser
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
JS = os.path.join(WEB, "trading", "leakcard.js")
RES = []


def _ver(html: str, name: str) -> int:
    """the smallest ?v=N of name in html (-1 when missing): every reference must carry at least the bump"""
    vs = [int(v) for v in re.findall(re.escape(name) + r"\?v=(\d+)", html)]
    return min(vs) if vs else -1


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"))


FIX = {"v": 1, "made": "2026-12-02 19:40 ET", "week": "2026-11-30",
       "line": "This week the bots leaked $682 vs the backtest: biggest = hand intervention 12-02 ($675, ATLAS 25K)",
       "week_leaked": -681.7, "week_windfall": 3148.49, "week_net": 2466.79,
       "since_live": {"leaked": -1387.86, "windfall": 5208.99, "net": 3821.13,
                      "top": [{"bucket": "hand intervention", "day": "2026-12-02", "usd": -675.2},
                              {"bucket": "platform error", "day": "2026-11-27", "usd": -604.52},
                              {"bucket": "not armed", "day": "2026-11-03", "usd": -54.14}, {"bucket": "x", "day": "2026-11-01", "usd": -1}]}}

HARNESS = r"""
import(process.argv[2]).then((M) => {
  const fix = JSON.parse(process.argv[3]);
  const v = M.view(fix);
  const junk = [null, 5, 'x', [], {}, { since_live: 'no' }, { line: 7, since_live: { top: [null, 3, { usd: 'a' }] } }].map((j) => { try { return M.view(j); } catch (e) { return 'THROW ' + e.message; } });
  console.log(JSON.stringify({ v, junk, usd: [M.usd(-1387.86), M.usd(3821.13), M.usd(0), M.usd(null)] }));
});
"""


def test_node():
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
        fh.write(HARNESS)
    try:
        r = subprocess.run(["node", fh.name, "file://" + JS, json.dumps(FIX)], capture_output=True, text=True, timeout=60)
        o = json.loads(r.stdout.strip().splitlines()[-1])
    finally:
        os.unlink(fh.name)
    v = o["v"]
    check("a. view: the week's line, 4 tiles (week leaked / luck / since-live net / since-live leaked), top 3 only",
          v["line"].startswith("This week the bots leaked $682") and [t["v"] for t in v["tiles"]] == ["−$682", "+$3,148", "+$3,821", "−$1,388"]
          and len(v["top"]) == 3 and v["top"][0] == {"what": "hand intervention", "day": "12-02", "usd": "−$675"}, v)
    check("a. view: leaked is 'bad', luck / a positive net 'good'", [t["t"] for t in v["tiles"]] == ["bad", "good", "good", "bad"], v["tiles"])
    check("a. usd(): sign + thousands, 0 plain, missing = dash", o["usd"] == ["−$1,388", "+$3,821", "$0", "—"], o["usd"])
    check("a. junk files never throw (null when nothing to show)", all(not (isinstance(j, str) and j.startswith("THROW")) for j in o["junk"])
          and o["junk"][:6] == [None] * 6, o["junk"])


def test_static():
    js = AK.read(JS)
    tj = AK.read(os.path.join(WEB, "trading", "trading.js"))
    html = AK.read(os.path.join(WEB, "trading", "index.html"))
    css = AK.read(os.path.join(WEB, "trading", "trading.css"))
    check("b. textContent only (no innerHTML / insertAdjacentHTML / eval), GET only (no POST / sendBeacon / storage)",
          not re.search(r"innerHTML|insertAdjacentHTML|eval\(|method:|sendBeacon|localStorage|XMLHttpRequest|fetch\(", js), "leakcard.js")
    check("b. trading.js reads ./leaks.json with its getJSON helper and draws the card; index.html has the card + bumped versions",
          "getJSON('./leaks.json')" in tj and "LK.draw($('leaks')" in tj and 'id="leakCard"' in html
          and _ver(html, "trading.js") >= 29 and _ver(html, "trading.css") >= 11)   # night-1217: at least the e5 bump (was ==, went stale at v30)
    block = css[css.find("e5-leakcard"):]
    cols = set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{3,6}\b", block))
    check("b. card colours = graphite (black cards #121518, grey #2f3235 / #3b3e41 / #7a7d80, gold #f1c14b, mint #77db89; no brown)",
          {"#121518", "#2f3235", "#7a7d80", "#f1c14b", "#77db89"} <= cols and not cols & {"#211c16", "#6e5424", "#4c5530", "#a0ac6e"}, cols)
    lj = os.path.join(WEB, "trading", "leaks.json")
    raw = AK.read(lj) if os.path.exists(lj) else ""
    check("b. leaks.json in the repo has no account id / e-mail", not re.search(r"MFFU[A-Z0-9]{6,}|@[a-z0-9-]+\.[a-z]", raw), "id or e-mail found")


def test_browser():
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("c. browser part skipped: no playwright", True)
        return
    for label, ov in (("file", {"/trading/leaks.json": json.dumps(FIX)}), ("missing", {"/trading/leaks.json": None})):
        srv, origin = AK.serve(ov)
        try:
            with AK.browser() as br:
                for w, hgt in ((390, 844), (1440, 900)):
                    ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=hgt)
                    AK.open_app(p, origin, "trading")
                    p.wait_for_function("document.querySelector('#leaks') && document.querySelector('#leaks').childElementCount > 0", timeout=20000)
                    st = p.evaluate("""() => { const c = document.getElementById('leakCard'), r = c.getBoundingClientRect();
                        return { text: c.innerText, tiles: c.querySelectorAll('.lk-tile').length, top: c.querySelectorAll('.lk-top li').length,
                                 pill: document.getElementById('leakPill').textContent, w: r.width, vis: r.height > 0,
                                 over: [...c.querySelectorAll('*')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length,
                                 bg: getComputedStyle(c.querySelector('.lk-tile') || c).backgroundColor }; }""")
                    if label == "file":
                        check(f"c. {w}px: the week's line + since-live net on the card (+$3,821 net, top 3 leaks)",
                              "This week the bots leaked $682" in st["text"] and "+$3,821" in st["text"] and st["tiles"] == 4 and st["top"] == 3
                              and st["pill"] == "+$3,821 net", st)
                        check(f"c. {w}px: card tiles are the Olympus card colour (#121518)", st["bg"] == "rgb(18, 21, 24)", st["bg"])
                    else:
                        check(f"c. {w}px: no leaks.json -> says so plainly ('No leak ledger yet'), pill 'Not yet'",
                              "No leak ledger yet" in st["text"] and st["pill"] == "Not yet", st)
                    check(f"c. {w}px ({label}): no sideways scroll, nothing in the card past the screen, taps >= 44 px, no page errors",
                          AK.no_sideways(p) and not st["over"] and not AK.taps(p) and not [e for e in errs if "leak" in e.lower()],
                          (st["over"], AK.taps(p), errs[:3]))
                    if label == "file":
                        AK.shot(p, f"leakcard_{w}")
                    ctx.close()
        finally:
            srv.shutdown()


def main() -> int:
    test_node()
    test_static()
    test_browser()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
