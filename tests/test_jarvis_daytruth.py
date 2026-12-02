"""JARVIS "how did we do today" = NinjaTrader's numbers (h7-voice 2026-12-02; Siri: "Hey Siri, how did we do today", jarvis/shortcuts.js).
tools/web_public/jarvis/bots.js ntDay(nt, now) + the recap ask: the PC's "nt" block (engine/nt_truth.tiny) -> the total today, each
account's $, $ to pass (evals) / to the $1,000 payout (ATLAS funded, MFFU from $0, at $2,100), open trades, in 2-3 spoken sentences.

  a. node, the 12-02 morning: +$1,694 (ATLAS -$1 by NinjaTrader, not the bot's +$676), $921 / $618 / $1,131 to pass, $1,217 to the payout,
     no open trades; open trades named with side + $; a 40-minute-old row says how old; yesterday's session = null (never "today"); an
     unknown quiet account left out, an unknown busy one named without its digits; no nt -> null; no last-4 / broker id in any word
  b. through the brain (createBrain + createBots on the real fixture board with nt laid in): "how did we do today", "how'd we do today",
     "recap" -> the NinjaTrader answer (intent bots_recap); without nt -> the old recap still answers
Run: python -X utf8 -m tests.test_jarvis_daytruth
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JV = os.path.join(ROOT, "tools", "web_public", "jarvis")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "argus", "home_real.json")
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


RUNNER = r"""
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
const [dir, fixPath] = process.argv.slice(1);
const U = (f) => pathToFileURL(dir + '/' + f).href;
const B = await import(U('bots.js'));
const BR = await import(U('brain.js'));
const MO = await import(U('modes.js'));
const out = {};
const NOW = Date.UTC(2026, 11, 2, 14, 0);                     // Wed Dec 2 2026, 09:00 ET
const T = NOW / 1000;
const nt = (t) => ({ t, a: [['6016', 'mffu50k_eval', 'F', 0, 52079, 1016, 30], ['6018', 'atlas', 'F', 0, 883, -1, 30], ['6019', 'b25k_2', 'F', 0, 25882, 339, 30],
  ['6020', 'rapid', 'F', 0, 25369, 340, 30], ['6017', null, 'F', 0, null, 0, null]] });
const cl = (x) => JSON.parse(JSON.stringify(x));
out.day = B.ntDay(nt(T - 120), NOW);
const op = nt(T - 120); op.a[1][2] = 'L2'; op.a[1][3] = 120; op.a[0][2] = 'S3'; op.a[0][3] = -45;
out.open = B.ntDay(op, NOW);
out.old = B.ntDay(nt(T - 40 * 60), NOW);
out.yday = B.ntDay(nt(T - 16 * 3600), NOW);                // Tue 17:00 ET: yesterday's session
out.eve = B.ntDay(nt(Date.UTC(2026, 11, 2, 23, 30) / 1000), Date.UTC(2026, 11, 2, 23, 45));   // 18:30 ET: the new session's own numbers
const un = nt(T - 60); un.a.push(['7777', 'MFFUEVRPD123457777', 'F', 0, 25210, 210, 10]); un.a.push(['8888', 'MFFUSF99990008888', 'L1', 35, 640, 0, 10]);
out.unknown = B.ntDay(un, NOW);
const pass = nt(T - 60); pass.a[0][4] = 53120; pass.a[1][4] = 2240;
out.pass = B.ntDay(pass, NOW);
out.none = [B.ntDay(null, NOW), B.ntDay({ t: T, a: [] }, NOW), B.ntDay({ a: [['1', 'atlas', 'F', 0, 1, 1, 0]] }, NOW)];

// b. through the brain, the real fixture board moved to now, with and without nt
const HR = JSON.parse(fs.readFileSync(fixPath, 'utf8'));
const shift = (o, d) => { if (Array.isArray(o)) return o.map((x) => shift(x, d)); if (o && typeof o === 'object') { const r = {}; for (const k of Object.keys(o)) r[k] = shift(o[k], d); return r; }
  return typeof o === 'number' && Number.isInteger(o) && o > 1.7e9 && o < 1.9e9 ? o + d : o; };
const home = shift(HR, T - 60 - HR.board.t);
const asLive = (h) => ({ ...(h.live || {}), board: h.board, pc: (h.live || {}).pc, t: h.board.t });
const mkStore = () => { const m = {}; return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: (k) => { delete m[k]; } }; };
const ask = async (qs, live) => {
  const st = mkStore(), modes = MO.createModes({ storage: st }), bots = B.createBots({ storage: st, now: () => NOW });
  const brain = BR.createBrain({ storage: st, fetch: async () => { throw new Error('no network'); }, getFacts: () => ({ now: NOW, live: { ...live, raw: live, err: null }, kalshiState: 'waiting', apps: [] }), now: () => NOW, modes, bots, zenithRoutes: false, zeus: false });
  const R = {}; for (const q of qs) { const r = await brain.ask(q); R[q] = { text: r.text, speak: r.speak || r.say, intent: r.intent }; } return R;
};
const withNt = asLive(home); withNt.nt = nt(T - 120);
out.brain = await ask(['how did we do today', "how'd we do today?", 'How did we do today?', 'recap'], withNt);
out.brainOld = await ask(['how did we do today'], asLive(home));
console.log(JSON.stringify(out));
"""


def main():
    if not shutil.which("node"):
        print("SKIP: no node")
        return 0
    p = subprocess.run(["node", "--input-type=module", "-e", RUNNER, JV, FIXTURE], capture_output=True, text=True, cwd=ROOT)
    if p.returncode:
        check("runs under node", False, p.stderr[-900:])
        return 1
    o = json.loads(p.stdout)
    d = o["day"]
    check("a. 12-02: total +$1,694 = NinjaTrader (ATLAS -$1, never the bot's +$676)", d["ok"] and d["total"] == 1694 and "+$676" not in json.dumps(d), d["total"])
    check("a. spoken, 3 sentences: the total + each account's $; $ to pass + ATLAS to the payout; open trades",
          d["say"] == "Today we're up 1,694 dollars by NinjaTrader: Zlarior 50K up 1,016, ATLAS down 1, Zlarior 25K #2 up 339, Rapid EOD 25K up 340. "
          "To pass: Zlarior 50K needs 921 dollars, Zlarior 25K #2 618, Rapid EOD 25K 1,131; ATLAS needs 1,217 for its 1,000-dollar payout. No open trades.", d["say"])
    check("a. screen lines: total, one per account with $ to pass / to the payout, open trades",
          d["lines"] == ["Today by NinjaTrader: +$1,694.", "Zlarior 50K: +$1,016 today · $921 to pass.", "ATLAS: -$1 today · $1,217 to the $1,000 payout.",
                         "Zlarior 25K #2: +$339 today · $618 to pass.", "Rapid EOD 25K: +$340 today · $1,131 to pass.", "No open trades."], d["lines"])
    check("a. the unmapped quiet row (no id, $0) is left out", len(d["rows"]) == 4, [r["name"] for r in d["rows"]])
    op = o["open"]
    check("a. open trades: side + size + open $ on screen, 'Open now: ...' spoken", op["open"] == 2 and "Zlarior 50K: +$1,016 today · $921 to pass · open short 3 -$45." in op["lines"]
          and op["say"].endswith("Open now: Zlarior 50K short, down 45; ATLAS long, up 120."), (op["lines"], op["say"]))
    check("a. a 40-minute-old NinjaTrader row says how old", o["old"]["old"] and "as of 40 minutes ago" in o["old"]["say"] and "(its numbers are 40 min old)" in o["old"]["lines"][0], o["old"]["say"])
    check("a. yesterday's session is never read as today (null); 18:30 ET reads the new session", o["yday"] is None and o["eve"] and o["eve"]["ok"], (o["yday"], bool(o["eve"])))
    u = o["unknown"]
    names = [r["name"] for r in u["rows"]]
    check("a. unknown accounts: a busy eval -> 'Another account' (to pass from 25K), a funded one in a trade -> 'Another funded account'; no digits",
          names[-2:] == ["Another account", "Another funded account"] and "Another account: +$210 today · $1,290 to pass." in u["lines"]
          and not re.search(r"\d{4}\b(?!,)|MFFU", " ".join(names)), u["lines"])
    pa = o["pass"]
    check("a. at the target / at the payout line", "Zlarior 50K: +$1,016 today · at the target." in pa["lines"] and "ATLAS: -$1 today · at the $1,000 payout line." in pa["lines"]
          and "Zlarior 50K is at its target" in pa["say"] and "ATLAS is at its 1,000-dollar payout line" in pa["say"], pa["lines"])
    check("a. no nt / empty / no time -> null (nothing made up)", o["none"] == [None, None, None], o["none"])
    allw = json.dumps([d, op, u, pa])
    check("a. never a last-4 or broker id in any word", not re.search(r"601[6-9]|6020|7777|8888|MFFU", allw), re.findall(r"601[6-9]|6020|7777|8888|MFFU", allw)[:5])
    br = o["brain"]
    for q in ("how did we do today", "how'd we do today?", "How did we do today?", "recap"):
        r = br[q]
        check(f"b. brain '{q}' -> the NinjaTrader answer (bots_recap, total + payout line spoken)", r["intent"] == "bots_recap" and r["text"].startswith("Today, by NinjaTrader")
              and "up 1,694 dollars by NinjaTrader" in (r["speak"] or "") and "1,000-dollar payout" in (r["speak"] or ""), r)
    ob = o["brainOld"]["how did we do today"]
    check("b. without NinjaTrader rows the old recap still answers", ob["intent"] == "bots_recap" and "NinjaTrader" not in ob["text"], ob)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
