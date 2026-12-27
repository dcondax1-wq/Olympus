"""PAYOUT FAN CHART (team-payfan): tools/web_public/nq/payfan.js renders payfan.json (built by tools/payfan_build.py). Node, ~1 s;
find-site-payfan 2026-12-02: the page draws DOM nodes (no HTML strings); a Chromium 390 x 844 check of the Accounts page (--static skips it).
    python -X utf8 -m tests.test_payfan [--static]
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:800]}"))


def main():
    data = json.load(open(os.path.join(NQ, "payfan.json"), encoding="utf-8"))
    check("json: 3 accounts, 60 sessions, label", len(data["accounts"]) == 3 and data["horizon"] == 60 and "2026-like" in data["market"])
    for k, a in data["accounts"].items():
        f = a["fan"]
        check(f"{k}: fan 10<=50<=90 and 60 long", len(f["p50"]) == 60 and all(x <= y <= z for x, y, z in zip(f["p10"], f["p50"], f["p90"])))
        if a["stage"] == "funded":
            check(f"{k}: a funded account never claims a 0% chance to be lost (null = not worked out)", a["blowup_pct"] is None or 0 < a["blowup_pct"] <= 100, a["blowup_pct"])
        else:
            check(f"{k}: blow-up is a percent", 0 <= a["blowup_pct"] <= 100)
    at = data["accounts"]["ATLAS 25K"]
    pause = json.load(open(os.path.join(NQ, "..", "renaissance", "trading_state.json"), encoding="utf-8"))["pause"]["until"]
    check("ATLAS: the $1,350 line is reached after the owner's pause, within 6 weeks of it (was pinned to Dec 21-28, before the pause)",
          data["dates"][0] >= pause and pause <= at["line_min_median_session_date"] <= "2027-02-16", (data["dates"][0], at["line_min_median_session_date"]))
    st = json.load(open(os.path.join(NQ, "payfan_state.json"), encoding="utf-8"))["accounts"]["ATLAS 25K"]
    check("ATLAS: best day $514.18 (Nov 20), and the cycle adds up to the balance", st["cycle_days"][0] == 514.18 and abs(sum(st["cycle_days"]) - st["profit"]) < 0.01, st)
    js = os.path.join(NQ, "payfan.js").replace("\\", "/")
    code = f"import('file://{js}').then(m=>{{const d=JSON.parse(require('fs').readFileSync('{os.path.join(NQ, 'payfan.json').replace(chr(92), '/')}','utf8'));" \
           "const h=m.cards(d);console.log(JSON.stringify({h,n:m.nice('2026-12-23'),u:m.usd(-1234.4),e:m.cards(null),p:m.heldUntil({pause:{from:'2026-12-22',until:'2027-01-05'}},'2026-12-26'),q:m.heldUntil({pause:{from:'2026-12-22',until:'2027-01-05'}},'2027-01-05'),k:m.html(m.heldNodes('2027-01-05'))}))}).catch(e=>{console.log('ERR '+e.stack);process.exit(1)})"
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=60)
    check("node renders", r.returncode == 0, r.stdout + r.stderr)
    o = json.loads(r.stdout.strip().splitlines()[-1])
    check("the pause holds the fan (no pass / payout date while trading is off), and it ends by itself", o["p"] == "2027-01-05" and o["q"] == "" and "On hold until Jan 5" in o["k"] and "%" not in o["k"], (o["p"], o["q"], o["k"]))
    h = o["h"]
    check("3 cards, 3 svgs", h.count("class=\"pf-card\"") == 3 and h.count("<svg") == 3)
    check("helpers", o["n"] == "Dec 23" and o["u"] == "-$1,234" and o["e"] == "")
    check("honest label", "2026-like market" in h and "not a promise" in h)
    check("no NaN/undefined in the page", "NaN" not in h and "undefined" not in h and "null" not in h)
    css = open(os.path.join(NQ, "payfan.css"), encoding="utf-8").read()
    sizes = [float(x) for x in re.findall(r"font(?:-size)?:\s*(?:\d{3}\s+)?(\d+(?:\.\d+)?)px", css)]
    check("every font >= 12 px", sizes and min(sizes) >= 12, sizes)
    check("OLYMPUS NIGHT: no brown/olive", not re.search(r"#(8b4513|556b2f|6b8e23|a0522d)", css, re.I))
    src = open(os.path.join(NQ, "payfan.js"), encoding="utf-8").read()
    check("text only: no innerHTML / outerHTML / insertAdjacentHTML / document.write in payfan.js", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", src))
    if "--static" not in sys.argv:
        browser(data)
    print(f"{sum(RES)}/{len(RES)}")
    return 0 if all(RES) else 1


def browser(data):
    """the Accounts page at 390 x 844: the fan section drawn from payfan.json as real nodes (cards, SVG charts in the SVG namespace,
    the (session N) note a <small>), no stray markup as text, no sideways scroll, no page error"""
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    sys.path.insert(0, ROOT)
    from tests import agora_kit as AK
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844)
            p.goto(f"{origin}/nq/accounts.html")
            p.wait_for_function("document.querySelectorAll('#payfan .pf-card').length > 0", timeout=60000)
            p.evaluate("() => document.querySelectorAll('details').forEach((d) => { d.open = true; })")   # inside Estimates (t-accounts 12-25)
            p.wait_for_timeout(300)
            o = p.evaluate("""() => { const s = document.getElementById('payfan');
              return { cards: s.querySelectorAll('.pf-card').length, svgs: [...s.querySelectorAll('svg')].filter((e) => e.namespaceURI === 'http://www.w3.org/2000/svg' && e.getBoundingClientRect().height > 50).length,
                paths: s.querySelectorAll('svg path.pf-med').length, clash: [...s.querySelectorAll('svg')].map((g) => { const r = [...g.querySelectorAll('text.pf-t')].map((t) => t.getBoundingClientRect()); let n = 0; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (r[i].left < r[j].right && r[j].left < r[i].right && r[i].top < r[j].bottom && r[j].top < r[i].bottom) n++; return n; }), small: s.querySelectorAll('dd small').length, txt: s.innerText, side: document.documentElement.scrollWidth <= innerWidth + 1 }; }""")
            n = len(data["accounts"])
            check(f"browser: {n} fan cards with {n} drawn SVG charts (median path each), the session notes as <small>, no '<' as text, no sideways scroll, no page error",
                  o["cards"] == n and o["svgs"] == n and o["paths"] == n and o["small"] >= 1 and "<" not in o["txt"] and "not a promise" in o["txt"] and o["side"] and not errs, (o, errs[:3]))
            check("browser: the payout / pass line labels in each chart never overlap (find-site-payfanlabel: 'full ask' sat on 'first payout')",
                  o["clash"] and not any(o["clash"]), o["clash"])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    sys.exit(main())
