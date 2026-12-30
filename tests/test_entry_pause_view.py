"""day-1222-f-truth: the owner's entry pause on every page (owner 12-22: "Don't take trades at all" until Tue Jan 5, the 7-day
keep-alive stays on). The PC's remote pause (engine/entry_pause.py) blocks every strategy entry, but its own verdict / glance /
windows still said "TRADING YOUR EVAL" / armed / "next entry window Wed ...". The site reads the pause from the post's "ep"
(when the PC sends it) or its GUARD event "new entries paused by you until Tue 05 Jan 00:00 ET" (ab.h / brd.ev):

  1. pc_feed.js merge -> ep {until, label, ka}, verdict PAUSED, model_state / glance stage + wait / board windows say paused
  2. no pause after its date, a newer resume event, or an "ep" without until; the PC's own "ep" wins over the event
  3. botlight.js: the pill says "paused until Tue Jan 5 · keep-alive on", never "armed" / "ATLAS trading"; the event in the
     core post (ab.h) is enough; the pause stays after the event rolls off, until its date
  4. ren-live.js ops / livecore health / acctcore botsOf: paused, never "N armed" / "ARMED"

  python -X utf8 -m tests.test_entry_pause_view
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
FAIL: list = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        FAIL.append(name)


T0 = 1797977503                                   # Tue 2026-12-22 17:11 ET (the real post's time)
JAN5 = 1799125200                                 # Tue 2027-01-05 00:00 ET
GUARD = "GUARD new entries paused by you until Tue 05 Jan 00:00 ET (resume_entr"


def post(**kw):
    p = {"v": 1, "kind": "le-live", "t": T0, "model_state": "LIT PAUSED (owner 12-21) - ATLAS trading | shadow: ...",
         "pc_verdict": {"code": "TRADING", "label": "TRADING YOUR EVAL", "level": "good", "reason": "routing", "t": T0},
         "pc": {"running": True, "model_state": "LIT PAUSED (owner 12-21) - ATLAS trading",
                "glance": {"bots": [{"id": "lit", "name": "Zlarior", "on": True, "armed": True, "stage": "Done for today (10/10)", "wait": "Next chance tomorrow"},
                                    {"id": "atlas", "name": "ATLAS", "on": True, "armed": True, "wait": "MACD: Done for today"}]}},
         "board": {"lit": {"window": {"open": False, "text": "next entry window Wed 02:00-15:30 ET"}, "waiting": "Market closed"},
                   "atlas": {"window": {"open": False, "text": "next entry window Wed 02:00-05:00 ET"}, "waiting": "MACD: Done"}},
         "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1]},
         "ab": {"h": [[T0 - 25000, "sr_nyreclaim", GUARD], [T0 - 3000, "", "late: this 5m open was first checked 62 s after it"]]},
         "k7": {"a": [{"id": "atlas", "on": True, "act": "2026-12-23", "hard": "2026-12-28"}]},
         "reporter": {"t": T0, "server": True, "nt": True, "nc": 1, "market_open": False}}
    p.update(kw)
    return p


JS = r"""
const path = require('path'), W = process.argv[1];
const F = require(path.join(W, 'pc_feed.js')), B = require(path.join(W, 'renaissance', 'botlight.js'));
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = {};
(async () => {
  for (const [k, c] of Object.entries(cases)) {
    const o = F.merge(c.post, []);
    const ep = F.pauseOf(c.post, c.now);
    const st = { core: null, heardT: 0, ext: {} };
    if (c.ext) B.fold(st, { time: c.post.t - 5, id: 'x' }, { kind: 'le-live-ext', x: c.ext }, c.now);
    B.fold(st, { time: c.post.t, id: 'c' }, c.post, c.now);
    const d = B.detail({ ...st, mode: 'live' }, c.now);
    out[k] = { ep, verdict: o.pc_verdict, ms: o.model_state, gl: o.pc.glance.bots.map((b) => [b.stage, b.wait, b.armed]),
               win: o.board.lit.window, light: d.m.text, rows: d.rows.map((r) => r.k + ': ' + r.v) };
  }
  const L = await import(path.join(W, 'nq', 'livecore.js')), A = await import(path.join(W, 'nq', 'acctcore.js'));
  const lite = F.merge(cases.paused.post, []);
  globalThis.Date.now = () => cases.paused.now * 1000;
  out.health = L.health(lite, cases.paused.now);
  out.bots = A.botsOf({ has: true, stage: 'Eval', name: 'Zlarior 50K' }, ['lit'], lite, lite.pc.glance);
  out.word = A.BOT_WORD.paused;
  process.stdout.write(JSON.stringify(out));
})();
"""


def run_node(cases):
    r = subprocess.run(["node", "-e", JS, WEB], input=json.dumps(cases), capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


def main() -> int:
    if not shutil.which("node"):
        print("SKIP no node")
        return 0
    cases = {
        "paused": {"post": post(), "now": T0 + 60},
        "after": {"post": post(), "now": JAN5 + 60},
        "resumed": {"post": post(ab={"h": [[T0 - 25000, "", GUARD], [T0 - 100, "", "entries resumed by you"]]}), "now": T0 + 60},
        "pc_ep": {"post": post(ep={"until": JAN5 - 86400, "label": "Mon Jan 4", "keepalive": False}), "now": T0 + 60},
        "pc_none": {"post": post(ep={}), "now": T0 + 60},
        "fbot_ep": {"post": post(ab={"h": []}, ep={"until": "2027-01-05", "ka": True}, model_state="Paused until Tue Jan 5 (keep-alive on) | LIT PAUSED (owner 12-21) | x"), "now": T0 + 60},
        "fbot_ms": {"post": post(ab={"h": []}, model_state="Paused until Tue Jan 5 (keep-alive on) | LIT PAUSED (owner 12-21) | x"), "now": T0 + 60},
        "fbot_hm": {"post": post(ab={"h": []}, ep={"until": "2026-12-22", "hm": "18:30", "ka": False}), "now": T0 + 60},
        "rolled": {"post": post(ab={"h": []}), "now": T0 + 60, "ext": {"brd": {"ev": [[T0 - 25000, "guard", "", GUARD]]}}},
    }
    o = run_node(cases)
    p = o["paused"]
    check("1a. the GUARD event -> ep until Tue Jan 5 00:00 ET, keep-alive on", p["ep"] and p["ep"]["until"] == JAN5 and p["ep"]["label"] == "Tue Jan 5" and p["ep"]["ka"] is True, p["ep"])
    check("1b. verdict PAUSED (never TRADING YOUR EVAL)", p["verdict"]["code"] == "PAUSED" and "TUE JAN 5" in p["verdict"]["label"], p["verdict"])
    check("1c. model_state / glance / window say paused, no 'ATLAS trading' / 'next entry window'",
          "PAUSED until Tue Jan 5" in p["ms"] and "ATLAS trading" not in p["ms"] and all(g[0] == "Paused until Tue Jan 5" for g in p["gl"])
          and "until Tue Jan 5" in p["win"]["text"] and "next entry" not in p["win"]["text"], (p["ms"], p["gl"], p["win"]))
    check("2a. no pause after its date", o["after"]["ep"] is None, o["after"]["ep"])
    check("2b. a newer resume event ends it", o["resumed"]["ep"] is None, o["resumed"]["ep"])
    check("2c. the PC's own ep wins (its date, keep-alive off)", o["pc_ep"]["ep"] and o["pc_ep"]["ep"]["label"].startswith("Mon Jan 4") and o["pc_ep"]["ep"]["ka"] is False, o["pc_ep"]["ep"])
    f = o["fbot_ep"]
    check("2e. f-bot's ep {until: '2027-01-05', ka: true} -> Jan 5 00:00 ET, keep-alive on; the light says it",
          f["ep"] and f["ep"]["until"] == JAN5 and f["ep"]["ka"] is True and "paused until Tue Jan 5 · keep-alive on" in f["light"], (f["ep"], f["light"]))
    check("2f. f-bot's model_state 'Paused until Tue Jan 5 ...' alone is enough", o["fbot_ms"]["ep"] and o["fbot_ms"]["ep"]["until"] == JAN5 and "paused until Tue Jan 5" in o["fbot_ms"]["light"], (o["fbot_ms"]["ep"], o["fbot_ms"]["light"]))
    check("2g. a same-day pause with hm 18:30 ET", o["fbot_hm"]["ep"] and o["fbot_hm"]["ep"]["until"] == 1797982200 and "18:30" in o["fbot_hm"]["ep"]["label"] and o["fbot_hm"]["ep"]["ka"] is False, o["fbot_hm"]["ep"])
    check("2d. an ep with no until = no pause", o["pc_none"]["ep"] is None, o["pc_none"]["ep"])
    check("3a. the bot light: paused + keep-alive on, never armed / ATLAS trading",
          "paused until Tue Jan 5" in p["light"] and "keep-alive on" in p["light"] and "armed" not in p["light"] and "ATLAS trading" not in p["light"], p["light"])
    check("3b. the light's sheet: a Trading row, accounts 'paused (keep-alive only)', no 'running · armed'",
          any(r.startswith("Trading: paused until Tue Jan 5") for r in p["rows"]) and not any("running · armed" in r for r in p["rows"]), p["rows"])
    check("3c. the light keeps the pause from an ext event when the core's rolled off", "paused until Tue Jan 5" in o["rolled"]["light"], o["rolled"]["light"])
    check("3d. after the date the light is the old one", "paused" not in o["after"]["light"], o["after"]["light"])
    h = o["health"]
    check("4a. NQ Live health: title paused, bots 'running, paused'", h["title"] == "Paused until Tue Jan 5" and all("paused" in b["text"] for b in h["bots"]), (h["title"], h["bots"]))
    check("4b. Accounts: botsOf -> paused, its word never ARMED", all(b["state"] in ("paused", "paper") for b in o["bots"]) and "ARMED" not in o["word"], (o["bots"], o["word"]))
    r = subprocess.run([shutil.which("node") or "node", os.path.join(ROOT, "tests", "test_one_pause_date.cjs"), "a"], capture_output=True, text=True, encoding="utf-8", timeout=60)   # 12-30: the PC's own pause and his word at once = the later date (its pages part: node tests/test_one_pause_date.cjs)
    check("5. two pauses at once: the feed, the light and the widget say the later date", r.returncode == 0 and "all good" in r.stdout, (r.stdout + r.stderr)[-400:])
    print(f"\nentry pause view: {'ALL PASS' if not FAIL else str(len(FAIL)) + ' FAIL'}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
