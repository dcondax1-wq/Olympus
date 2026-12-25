"""PC health: the data channel ("df") and ATLAS funded's record ("ab") as plain lines (day-quick2, 2026-11-28).

    python -X utf8 -m tests.test_pchealth_df          # ~1 s, node only

  a. no df / ab in the post: grey, "does not send ... yet" (never made up)
  b. df OK: "Data channel OK: last check 3 min ago", "ntfy budget: 180 of 250 messages used today (resets in 2.0 h)": green
  c. df failed + 247 of 250: red, the error in plain words, "nothing to do: the budget resets by itself"
  d. ab: no open trade, today's skips + the last reason, the combo accounts as last 4: green
  e. ab: a trade of an EARLIER day still open, or STARTUP DISARMED: red with the plain fix
  f. ab.sw (wave1211 shield-shadow, engine/atlas_shield.tiny): one plain line "Shield (paper shadow): ON, last 40 ATLAS trades -2.31R;
     5 signal(s) tagged, 2 it would have skipped (saving $640 so far)"; warming up under 40; never changes the check's colour
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = []
JS = r"""
const P = require(process.argv[1]);
const now = 1795897000, base = { t: now - 300 };
const pick = (L) => Object.fromEntries(P.checks(L, { now }).checks.filter((c) => ['datach', 'atlasrec'].includes(c.id)).map((c) => [c.id, c]));
console.log(JSON.stringify({
  none: pick(base),
  ok: pick({ ...base, df: { p: [now - 200, 1, 3], s: now - 4000, nu: [180, now + 7200] }, ab: { o: null, hn: 1, h: [[now - 3600, 'sr_nyreclaim', 'size 0 (soft daily loss)']], cb: ['7316', '7361'] } }),
  sw: pick({ ...base, ab: { o: null, hn: 0, h: [], sw: { on: 1, l: -2.31, n: 40, t: 5, w: 2, u: -640 } } }),
  swarm: pick({ ...base, ab: { o: null, hn: 0, h: [], sw: { on: 0, l: 1.2, n: 12, t: 1, w: 0, u: 0 } } }),
  bad: pick({ ...base, df: { p: [now - 200, 0, 0], e: [now - 500, 'ntfy.sh rate limit'], nu: [247, now + 3600] }, ab: { o: 1795164300, hn: 3, h: [[now - 600, '', 'STARTUP DISARMED until reconciled: x']], cb: [] } }),
}));
"""


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"))


def main():
    node = shutil.which("node")
    if not node:
        print("node missing: skipped")
        return 0
    r = subprocess.run([node, "-e", JS, os.path.join(ROOT, "tools", "web_public", "nq", "pchealth_core.js")], capture_output=True, text=True, timeout=60)
    o = json.loads(r.stdout)
    n, k, b = o["none"], o["ok"], o["bad"]
    check("a. nothing sent: both grey, 'does not send ... yet'", n["datach"]["state"] == n["atlasrec"]["state"] == "grey"
          and "does not send" in n["datach"]["say"] and "does not send" in n["atlasrec"]["say"], n)
    check("b. data channel OK + 'ntfy budget: 180 of 250 messages used today (resets in 2.0 h)': green", k["datach"]["state"] == "green"
          and k["datach"]["say"].startswith("Data channel OK: last check 3 min ago") and "180 of 250" in k["datach"]["say"] and "2.0 h" in k["datach"]["say"], k["datach"])
    check("c. failed check + 247 of 250: red, the error, 'the budget resets by itself'", b["datach"]["state"] == "red"
          and "FAILED" in b["datach"]["say"] and "rate limit" in b["datach"]["say"] and "resets by itself" in (b["datach"]["fix"] or ""), b["datach"])
    check("d. ATLAS funded: no open trade, 1 skip + its reason, combo on 2 accounts (counted: no account digits on a public page): green", k["atlasrec"]["state"] == "green"
          and "No open trade" in k["atlasrec"]["say"] and "size 0" in k["atlasrec"]["say"] and "ATLAS combo on 2 accounts" in k["atlasrec"]["say"] and "7316" not in k["atlasrec"]["say"], k["atlasrec"])
    check("e. a trade of 2026-11-20 still open + STARTUP DISARMED: red, plain fix, combo off", b["atlasrec"]["state"] == "red"
          and "2026-11-20 is still marked OPEN" in b["atlasrec"]["say"] and "combo: off" in b["atlasrec"]["say"] and "Nothing to type" in (b["atlasrec"]["fix"] or ""), b["atlasrec"])
    w, wa = o["sw"]["atlasrec"], o["swarm"]["atlasrec"]
    check("f. shield shadow ON: 'Shield (paper shadow): ON, last 40 ATLAS trades -2.31R; 5 signal(s) tagged, 2 it would have skipped "
          "(saving $640 so far)', still green", w["state"] == "green" and "Shield (paper shadow): ON, last 40 ATLAS trades -2.31R; 5 signal(s) "
          "tagged, 2 it would have skipped (saving $640 so far)." in w["say"], w)
    check("f. shield warming: 'off, last 12 ATLAS trades +1.20R (warming up, 40 needed)'; no sw = no shield words",
          "off, last 12 ATLAS trades +1.20R (warming up, 40 needed); 1 signal(s) tagged, 0 it would have skipped." in wa["say"]
          and "Shield" not in k["atlasrec"]["say"], wa)
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
