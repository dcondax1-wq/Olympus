"""w1211 botland: the four wave-1211 bot branches TOGETHER in one PC status post (tools/pc_report.split).

  a. a fat core (every core block at a realistic worst size) + ab.sw (shield-shadow, <= 60 B) + yd (~64 B) + the order-flow lane's
     "ofl" with POSEIDON's HC / DF rows (of-live) + "ofe" (of-edge, <= 120 B): every post stays under MAX_STATUS_BYTES (ntfy 4,096)
  b. the core keeps ab.sw and yd; "ofe" rides the LAST ext slot (after EXT_LAST), never the core
  c. the same with a damaged / oversized "ofe" file: pc_report.full refuses it (never fattens a post)

    python -X utf8 -m tests.test_w1211_combo
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import pc_report as P  # noqa: E402

RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"   -> {str(info)[:400]}"))


def size(d) -> int:
    return len(json.dumps(d, separators=(",", ":"), default=str).encode())


def main() -> int:
    t = 1_765_400_000
    sw = {"on": 1, "l": -178.62, "n": 40, "t": 99999, "w": 99999, "u": -999999}          # tests/test_atlas_shield worst case
    yd = {"d": "2026-12-10", "f": -1234.5, "u": 1234.5, "n": 12, "s": "ok"}
    ofe = {"n": 9999, "e": "12*,-3,4*,-", "v": "P40/131,F12/88,W0/-,W3/-,P61/122,F9/71"}
    ofl = {"on": True, "account": "Sim102", "sim": True, "day": "2026-12-10", "line": "x" * 120,
           "today": {"signals": 3, "filled": 2, "closed": 2, "won": 1, "R": 1.2, "open": 0},
           "trades": [{"id": f"A|{i}", "st": "closed", "R": 1.0, "why": "y" * 40} for i in range(12)],
           "hd": [{"rule": "HC", "dir": "long", "status": "closed", "R": -1.0, "gap": 1.5, "why": "z" * 60} for _ in range(4)]}
    ab = {"sw": sw, "cb": ["...1234", "...5678", "...9012", "...3456"], "x": "a" * 400}
    out = {"v": 1, "kind": "le-live", "src": "pc_report", "t": t, "ab": ab, "yd": yd, "ofe": ofe, "ofl": ofl,
           "pc": {"ok": True, "note": "p" * 600}, "board": {"accounts": [{"n": "b" * 30, "r": 1}] * 8},
           "price": 21000.25, "day_pnl": -12.5, "ods": {"k": {"v": 1, "s": "w"}, "c": {"v": 1}}, "nt": {"ok": 1, "a": "n" * 300}}
    for k in ("rc", "ck", "op", "rd", "fl", "brd", "life", "mf", "k7", "pr", "at", "zl", "learn", "lab", "ap", "bg", "ofp"):
        out[k] = {"z": k * 150}                                                           # every ext block present, mid-sized
    core, exts = P.split(out)
    posts = [core] + list(exts)
    big = max(size(p) for p in posts)
    check(f"a. all four branches' blocks at once: {len(posts)} posts, the biggest {big} B <= {P.MAX_STATUS_BYTES}",
          big <= P.MAX_STATUS_BYTES, [size(p) for p in posts])
    check("b. the core keeps ab.sw (shield-shadow) and yd (yesterday's $)",
          (core.get("ab") or {}).get("sw") == sw and core.get("yd") == yd, (core.get("ab"), core.get("yd")))
    where = [i for i, p in enumerate(posts) if "ofe" in (p.get("x") or {})]
    check("b. 'ofe' (of-edge) never in the core; it rides an ext post (or is the one cut first)",
          "ofe" not in core and (len(where) <= 1), where)
    c3, e3, rot = P.split3(out)
    lane = [i for i, p in enumerate(list(e3) + ([rot] if rot else [])) if "ofl" in (p.get("x") or {})]
    check("b. 'ofl' with POSEIDON's 4 HC / DF rows still reaches the phone (an ext post, else the rotating 3rd part), "
          f"the rotating part {size(rot) if rot else 0} B <= {P.MAX_STATUS_BYTES}",
          len(lane) == 1 and (not rot or size(rot) <= P.MAX_STATUS_BYTES), lane)
    fat = P.full({"t": t, "ofe": {"n": 1, "e": "e" * 400, "v": "v"}})
    check("c. a damaged / oversized ofedge_tiny.json never reaches a post (full() drops it)", "ofe" not in fat, fat.get("ofe"))
    odd = P.full({"t": t, "ofe": {"n": 1, "e": "1,2", "evil": "x" * 50}})
    check("c. only its known keys pass", (odd.get("ofe") or {}) == {"n": 1, "e": "1,2"}, odd.get("ofe"))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
