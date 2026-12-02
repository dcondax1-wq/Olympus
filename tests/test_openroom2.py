"""OPEN-TRADE ROOM on the other pages (find-site-openroom2 2026-12-02, base find-site-openroom): Board, Trading Home, Aegis, Ares and
Jarvis now take an open LOSING trade off the drawdown room like the NQ pages (MFFU's floor counts open $ intraday; a gain adds nothing).
Shared helpers: pc_feed.js openUsd (the PC glance's position $, else the board card's position x the price) + liveRoom.

  a. node: openUsd / liveRoom; Trading Home's account rows; Ares' drawdownLeft; Aegis' accounts; Jarvis' accountsOf: Zlarior long 4 MNQ
     at 26,800 with NQ at 26,745.25 (-$438) = $571 of room (was $1,009); a winning trade and no trade = $1,009
  b. Chromium 390 x 844: the Board's Zlarior row says Room $571 with 'open trade -$438 counted · $1,009 when flat'; flat = $1,009

    python -X utf8 -m tests.test_openroom2 [--static]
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
WEB = AK.WEB
POST = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")


def lite(pos_kind):
    """the PC's real post of 2026-11-27 moved to now; pos_kind: 'glance' (-$438 in the glance), 'board' (a position on the board card,
    $ from the price), 'win' (+$250 in the glance) or None (flat)"""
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
    pos = {"side": "LONG", "qty": 4, "entry": 26800.0, "stop": 26740.0, "target": 26990.0}
    for b in p["pc"]["glance"]["bots"]:
        if b["id"] == "lit" and pos_kind in ("glance", "win"):
            b["pos"] = {**pos, "now_usd": -438.0 if pos_kind == "glance" else 250.0, "risk_usd": 480.0}
    if pos_kind == "board":
        p["board"]["lit"]["position"] = dict(pos)
    return p


NODE = r"""
const path = require('path'), W = process.argv[1], X = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
globalThis.window = globalThis;
const F = require(path.join(W, 'pc_feed.js')); globalThis.PC_FEED = F;
const TH = require(path.join(W, 'nq', 'trading_home_core.js'));
(async () => {
  const AR = await import(path.join(W, 'ares', 'arescore.js')), AG = await import(path.join(W, 'aegis', 'aegiscore.js')), JB = await import(path.join(W, 'jarvis', 'biz.js'));
  const out = {};
  for (const k of Object.keys(X).filter((x) => x !== '_home')) {
    const L = X[k], h = F.homeOver(JSON.parse(X._home), L, L.t + 60, null);
    const zrow = TH.accountRows(L).find((r) => /Zlarior 50K/.test(r.name)) || {};
    const acc = AR.accountFromHome({ ...h, accounts: (h.accounts || []).filter((a) => a.id === 'mffu50k_eval') });
    const dd = acc ? AR.drawdownLeft(AR.EMBEDDED, { plan: '50k' }, acc) : null;
    const ag = AG.buildAccounts(h, null, null).accounts.find((a) => a.key === 'zlarior') || {};
    const jl = { ...L, lit: L.board.lit, atlas: L.board.atlas };
    const jz = JB.accountsOf(jl).find((a) => a.key === 'lit') || {};
    out[k] = { open: F.openUsd(L, 'lit'), th: zrow.room, thText: zrow.room != null ? TH.rowText(zrow) : '', ares: dd && Math.round(dd.room * 100) / 100, aegis: ag.room, aegisNote: ag.roomNote || '', jarvis: jz.room };
  }
  out.lr = [F.liveRoom(1009.32, -438), F.liveRoom(1009.32, 250), F.liveRoom(null, -438), F.liveRoom(1009.32, null)];
  console.log(JSON.stringify(out));
})().catch((e) => console.log(JSON.stringify({ err: String(e && e.stack || e) })));
"""


def part_a():
    X = {k: lite(k if k != "flat" else None) for k in ("glance", "board", "win", "flat")}
    X["_home"] = open(os.path.join(ROOT, "tests", "fixtures", "truth", "site", "home.json"), encoding="utf-8").read()
    tmp = os.path.join(ROOT, "scratch", "openroom2_in.json")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in X.items()}, f)
    r = subprocess.run(["node", "-e", NODE, WEB, tmp], capture_output=True, text=True, timeout=90)
    o = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"err": r.stderr[-600:]}
    if "err" in o:
        check("a. node ran", False, o["err"][-800:])
        return
    lr = o["lr"]
    check("a. pc_feed.liveRoom: -$438 open on $1,009.32 = $571.32 with the note; a gain, no room, no open $ = unchanged, no note",
          lr[0] == {"room": 571.32, "note": "open trade -$438 counted · $1,009 when flat"} and lr[1] == {"room": 1009.32, "note": ""}
          and lr[2]["room"] is None and lr[3] == {"room": 1009.32, "note": ""}, lr)
    g, b, w, f = o["glance"], o["board"], o["win"], o["flat"]
    check("a. pc_feed.openUsd: the glance's -$438; a board-card position at 26,800 with NQ at 26,745.25 = -$438; a winner +$250; flat = null",
          g["open"] == -438 and b["open"] == -438 and w["open"] == 250 and f["open"] is None, (g["open"], b["open"], w["open"], f["open"]))
    for name, v in (("glance", g), ("board card", b)):
        check(f"a. open -$438 ({name}): Trading Home, Ares, Aegis and Jarvis all say $571 of room for Zlarior 50K (not $1,009)",
              round(v["th"]) == 571 and "open trade -$438 counted" in v["thText"] and round(v["ares"]) == 571 and round(v["aegis"]) == 571
              and "counted" in v["aegisNote"] and round(v["jarvis"]) == 571, v)
    check("a. a winning trade and flat: every page keeps the closed $1,009 (a gain adds nothing)",
          all(round(v["th"]) == 1009 and round(v["ares"]) == 1009 and round(v["aegis"]) == 1009 and round(v["jarvis"]) == 1009 and "counted" not in v["thText"] for v in (w, f)), (w, f))


def part_b():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for kind, want in (("glance", "$571"), (None, "$1,009")):
                L = lite(kind)
                nd = json.dumps({"event": "message", "time": L["t"], "message": json.dumps(L)}) + "\n"
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": nd})
                p.goto(f"{origin}/board/")
                p.wait_for_timeout(4000)
                t = p.evaluate("document.body.innerText")
                lines = t.splitlines()
                i = next((k for k, x in enumerate(lines) if x.strip() == "Room"), None)
                ok = i is not None and lines[i + 1].strip() == want and (("open trade -$438 counted · $1,009 when flat" in t) == (kind is not None))
                check(f"b. Board at 390, {'open -$438' if kind else 'flat'}: Zlarior's Room {want}{' + the note' if kind else ', no note'}; no sideways scroll, no page error",
                      ok and AK.no_sideways(p) and not errs, ([x for x in lines if "Room" in x or "counted" in x][:5], lines[i + 1] if i is not None else None, errs[:2]))
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    part_a()
    if "--static" not in sys.argv:
        part_b()
    AK.finish()
