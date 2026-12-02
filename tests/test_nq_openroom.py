"""OPEN-TRADE ROOM (find-site-openroom 2026-12-02): an open LOSING trade counts against the drawdown room on the NQ pages, the way MFFU
counts it (the floor is hit intraday with the open $ included) and the way the MFFU center already did (business/mffucenter room_now):
room now = the closed room + min(0, open $). A winning trade adds nothing. Paper only, no network.

  a. node: acctcore.roomNow and nqdesk.liveRoom (loss counted, gain / no trade / unknown = the closed room, the note's words)
  b. Chromium 390 x 844 on the PC's real post of 2026-11-27 (moved to now) with Zlarior long 4 MNQ and -$438 open in its glance:
     the Accounts card, the Live card and the NQ home tile all say $571 (not the closed $1,009) with 'open trade -$438 counted';
     the same post flat says $1,009 and no note; no sideways scroll, no page error

    python -X utf8 -m tests.test_nq_openroom [--static]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(AK.WEB, "nq")
POST = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")


def part_a():
    js = """
import * as A from './acctcore.js';
import * as D from './nqdesk.js';
const pos = (now) => ({ state: 'in', pos: { now } });
console.log(JSON.stringify({ loss: A.roomNow(1009.32, pos(-438), 2000), gain: A.roomNow(1009.32, pos(250), 2000), flat: A.roomNow(1009.32, { state: 'wait', pos: null }, 2000),
  unknown: A.roomNow(1009.32, pos(null), 2000), none: A.roomNow(null, pos(-438), 2000), past: A.roomNow(300, pos(-438), 2000),
  dl: D.liveRoom(1009.32, -438), dg: D.liveRoom(1009.32, 250), dn: D.liveRoom(1009.32, null) }));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, cwd=NQ, timeout=60)
    if r.returncode:
        check("a. node ran", False, r.stderr[-600:])
        return
    o = json.loads(r.stdout)
    L = o["loss"]
    check("a. roomNow: $1,009.32 closed with -$438 open = $571.32, counted, 29% of $2,000, 'open trade -$438 counted · $1,009 when flat'",
          L["room"] == 571.32 and L["counted"] and abs(L["frac"] - 0.2857) < 0.001 and L["note"] == "open trade -$438 counted · $1,009 when flat", L)
    check("a. roomNow: a winning trade, no trade, an unknown open $ = the closed room, nothing counted, no note; no room = null",
          all(o[k]["room"] == 1009.32 and not o[k]["counted"] and o[k]["note"] == "" for k in ("gain", "flat", "unknown")) and o["none"]["room"] is None, o)
    check("a. roomNow: a loss bigger than the room goes below $0 (the floor is hit: never hidden), frac 0",
          o["past"]["room"] == -138 and o["past"]["frac"] == 0, o["past"])
    check("a. nqdesk.liveRoom: the same rule (loss counted with the same note; gain / unknown = closed, no note)",
          o["dl"] == {"room": 571.32, "note": "open trade -$438 counted · $1,009 when flat"} and o["dg"] == {"room": 1009.32, "note": ""} and o["dn"]["room"] == 1009.32, o)


def post(open_usd):
    p = json.load(open(POST, encoding="utf-8"))
    t0, d = p["t"], int(time.time()) - 90 - p["t"]

    def shift(o):
        if isinstance(o, dict):
            return {k: shift(v) for k, v in o.items()}
        if isinstance(o, list):
            return [shift(v) for v in o]
        if isinstance(o, int) and not isinstance(o, bool) and t0 - 40 * 86400 < o < t0 + 86400:
            return o + d
        return o
    p = shift(p)
    if open_usd is not None:
        for b in p["pc"]["glance"]["bots"]:
            if b["id"] == "lit":
                b["pos"] = {"side": "LONG", "qty": 4, "entry": 26800.0, "stop": 26740.0, "target": 26990.0, "risk_usd": 480.0, "now_usd": open_usd, "tgt_usd": 1520.0}
        p["pc"]["position"] = True
    return json.dumps({"event": "message", "time": p["t"], "message": json.dumps(p)}) + "\n"


def part_b():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    # the NQ home needs a site home.json, else it shows its DEMO numbers: the repo's published-site fixture (tests/fixtures/truth/site)
    home = open(os.path.join(ROOT, "tests", "fixtures", "truth", "site", "home.json"), "rb").read()
    srv, origin = AK.serve({"/home.json": home})
    try:
        with AK.browser() as br:
            for label, usd in (("open -$438", -438.0), ("flat", None)):
                nd = post(usd)
                seen = {}
                for page, sel in (("nq/accounts.html", "#cards .ac-card, .ac-card"), ("nq/live.html", ".lv-acct, .lv-kv"), ("nq/index.html", ".hx-room")):
                    ctx, p, errs, _seen, off = AK.page(br, origin, w=390, h=844, storage={"olympus.theme": "night"}, mock={"json?poll=1": nd})
                    p.goto(f"{origin}/{page}")
                    try:
                        p.wait_for_selector(sel, timeout=30000)
                    except Exception:
                        pass
                    p.wait_for_timeout(2500)
                    txt = p.evaluate("document.body.innerText")
                    seen[page] = {"txt": txt, "side": AK.no_sideways(p), "errs": errs}
                    ctx.close()
                for page, v in seen.items():
                    t = v["txt"]
                    if usd is None:
                        ok = "$1,009" in t and "open trade -$" not in t
                    else:
                        ok = "$571" in t and "open trade -$438 counted · $1,009 when flat" in t and "$133" not in t and "$571 when flat" not in t   # never counted twice
                    check(f"b. {label}: {page} says {'$571 with the open loss counted' if usd is not None else '$1,009, no note'}; no sideways scroll, no page error",
                          ok and v["side"] and not v["errs"], (page, [ln for ln in t.splitlines() if "$571" in ln or "1,009" in ln or "counted" in ln][:6], v["errs"][:2]))
    finally:
        srv.shutdown()


if __name__ == "__main__":
    part_a()
    if "--static" not in sys.argv:
        part_b()
    AK.finish()
