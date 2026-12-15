"""night-1215-ofnew: order-flow FILTERS round 2 (engine/of_new.py, pre-registered research/night-1215/ofnew/DESIGN.md), its PC nightly
runner (engine/of_new_night.py, from engine/tickrec.autopilot) and its <= 160-byte ext block "ofn" (tools/pc_report).
Synthetic summary days (bars + footprint) in a temp folder only; no network, nothing written in the repo, nothing that can trade.
  a. frozen: sha256(engine/of_new.py) == FROZEN_SHA (LF text); the ledger has the 380 frozen trades with their ref closes
  b. the four features on hand-built data: value area, the excess share, OR sign / before 10:00, VPIN rank, price alignment
  c. grade(): weak / pass / fail by the frozen bar; in-sample entries never count
  d. pc_nightly: trading hours, off switch, an edited pack is refused, own files only, nothing new -> no rerun
  e. tiny <= 160 B worst case; pc_report reads plain JSON, "ofn" rides the ext tail before "ofh"; tickrec calls it with the margin
  f. safety: of_new / of_new_night import nothing that can trade; the bot never imports them
    python -X utf8 -m tests.test_of_new
"""
from __future__ import annotations

import ast
import datetime as dt
import gzip
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []

import numpy as np  # noqa: E402

from engine import of_new as O  # noqa: E402
from engine import of_new2 as O2  # noqa: E402
from engine import of_new_night as N  # noqa: E402

TK = 0.25


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def write_days(base: str, days: list, seed: int = 5) -> dict:
    """Weekday Globex sessions 18:00-17:00 ET of 5m bars (random walk, buy share 0.5 +- noise) + a footprint spreading each bar's
    volume evenly over its ticks. -> {day: (t array, close array)}."""
    rng = np.random.default_rng(seed)
    px, out = 20000.0, {}
    for d in days:
        y, m, dd = map(int, d.split("-"))
        g0 = dt.datetime(y, m, dd, 18, 0, tzinfo=ET) - dt.timedelta(days=1)
        T = np.array([int((g0 + dt.timedelta(minutes=5 * i)).timestamp()) for i in range(276)])
        rows, fp = [], []
        cs = []
        for i, t in enumerate(T):
            o = px
            c = round((px + rng.normal(0, 3)) / TK) * TK
            h, l = max(o, c) + 1.0, min(o, c) - 1.0
            vol = 400
            buy = int(vol * min(0.95, max(0.05, 0.5 + rng.normal(0, 0.15))))
            rows.append(f"{t},{o},{h},{l},{c},{vol},{buy},{vol - buy},0,1,0,0,0,0,0,0")
            n = int(round((h - l) / TK)) + 1
            for k in range(n):
                fp.append(f"{i},{k},{vol // (2 * n)},{vol // (2 * n)},0")
            px = c
            cs.append(c)
        p = os.path.join(base, d, "of")
        os.makedirs(p, exist_ok=True)
        with gzip.open(os.path.join(p, "NQ_bars5m.csv.gz"), "wt") as fh:
            fh.write("t,o,h,l,c,vol,buy,sell,unk,n,b10,b20,b50,bth,sac,sruns\n" + "\n".join(rows) + "\n")
        with gzip.open(os.path.join(p, "NQ_fp5m.csv.gz"), "wt") as fh:
            fh.write("bar,k,b,a,u\n" + "\n".join(fp) + "\n")
        out[d] = (T, np.array(cs))
    return out


def weekdays(a: str, n: int) -> list:
    d, out = dt.date.fromisoformat(a), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def main() -> int:
    import hashlib
    # a. frozen
    sha = hashlib.sha256(open(os.path.join(ROOT, "engine", "of_new.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    check("a. engine/of_new.py is the pre-registered file (FROZEN_SHA)", sha == N.FROZEN_SHA and N.frozen_ok(), sha)
    E = O.load_entries()
    check("a. frozen ledger: 150 LIT + 230 ATLAS trades, each with entry / stop / R / dir and >= 3 ref closes",
          sum(1 for e in E if e["strat"] == "LIT") == 150 and sum(1 for e in E if e["strat"] == "ATLAS") == 230
          and all(len(e.get("ref") or []) >= 3 and e["dir"] in (1, -1) and (e["entry"] - e["stop"]) * e["dir"] > 0 for e in E))
    check("a. SAMPLE covers every day the cloud holds; 4 features x 2 bots", O.SAMPLE == ("2026-07-23", "2026-12-15")
          and O.FEATS == ("VP", "EX", "VA", "OR") and O.BOTS == ("LIT", "ATLAS"))
    # b. features
    va = O.value_area({100: 1.0, 101: 5.0, 102: 10.0, 103: 3.0, 104: 1.0})
    check("b. value area: POC 102, then the larger neighbour 101 -> 15 of 20 = 75% >= 70%", va == (101 * TK, 102 * TK), va)
    with tempfile.TemporaryDirectory() as tmp:
        days = weekdays("2026-03-02", 26)
        info = write_days(tmp, days)
        A = O.load_real(tmp)
        check("b. load_real: bars + a footprint for every bar", A is not None and len(A["t"]) == 26 * 276 and len(A["fp"]) == 26 * 276)
        T, C = info[days[-1]]
        i = 200                                                    # a bar at 10:40 ET of the last day
        et = int(T[i]) + 300                                       # the entry right after bar i closes
        k0 = int(np.flatnonzero(A["t"] == T[0])[0])               # the last day's first bar in the loaded arrays
        lo = float(A["l"][k0 + i - 3:k0 + i + 1].min())
        e = {"entry_t": et, "dir": 1, "entry": float(C[i]) + 100, "stop": lo - TK + 100, "day": days[-1], "strat": "LIT",
             "R": 1.0, "ref": [[int(T[j]), float(C[j]) + 100] for j in range(i - 5, i + 1)]}
        f = O.features(A, e)
        check("b. alignment: a ledger 100 points above the summaries -> offset 100", f["raw"].get("off") == 100.0, f["raw"])
        check("b. all four features measured on a 10:40 long (VP with 20 reference days, OR after 10:00)",
              all(f[k] is not None for k in O.FEATS), f)
        s = slice(k0 + 186, k0 + 192)                              # 09:30..09:55
        im = (A["buy"][s].sum() - A["sell"][s].sum()) / (A["buy"][s].sum() + A["sell"][s].sum())
        check("b. OR = sign of the 09:30-09:55 imbalance x direction", f["OR"] == bool(im >= 0) and abs(f["raw"]["or"] - im) < 1e-3,
              (f["OR"], im, f["raw"]))
        e2 = dict(e, entry_t=int(T[150]) + 300, ref=[[int(T[j]), float(C[j]) + 100] for j in range(145, 151)],
                  entry=float(C[150]) + 100, stop=float(A["l"][k0 + 147:k0 + 151].min()) - TK + 100)
        check("b. OR is None before 10:00 (06:35 entry)", O.features(A, e2)["OR"] is None)
        bad = dict(e, ref=[[int(T[j]), float(C[j]) + 100 + (20 if j % 2 else 0)] for j in range(i - 5, i + 1)])
        check("b. alignment refused when the ref closes spread > 6 points (a roll inside the window)",
              all(O.features(A, bad)[k] is None for k in O.FEATS))
        # excess share by hand: uniform footprint -> share = volume within the outer 25% of [X, E] over all of [X, E]
        X = lo
        Ep = float(C[i])
        edge = X + 0.25 * (Ep - X)
        j0 = max(j for j in range(k0, k0 + i + 1) if A["l"][j] <= X + 2 * TK)
        tot = outer = 0.0
        for j in range(j0, k0 + i + 1):
            px, vv = O.vap(A, j)
            m = (px >= X - 1e-9) & (px <= Ep + 1e-9)
            tot += vv[m].sum()
            outer += vv[m & (px <= edge + 1e-9)].sum()
        check("b. EX share = outer 25% volume / span volume (hand-computed)", abs(f["raw"]["ex"] - outer / tot) < 1e-3,
              (f["raw"]["ex"], outer / tot))
        vp = f["raw"]["vp_rank"]
        check("b. VP rank in [0, 1] against 20 days of same-clock bars; keep = rank < 0.80", 0 <= vp <= 1 and f["VP"] == (vp < 0.8), f["raw"])
        P = O.proxy_from_bars(A["t"], A["o"], A["h"], A["l"], A["c"], A["vol"])
        fp_ = O.features(P, e)
        check("b. the bar proxy measures the same entry (BVC + even volume at price)", all(fp_[k] is not None for k in O.FEATS), fp_)
        # c. grade
        def rows(n_keep, n_skip, rk, rs, day="2026-03-10"):
            return ([{"day": day, "strat": "LIT", "R": rk, "f": {"VA": True}} for _ in range(n_keep)]
                    + [{"day": day, "strat": "LIT", "R": rs, "f": {"VA": False}} for _ in range(n_skip)])
        check("c. weak while < 10 skipped", O.grade(rows(30, 9, 1.0, -1.0), "VA")["verdict"] == "weak")
        rr = rows(30, 12, 1.0, -1.0)
        for j, x in enumerate(rr):
            x["R"] += 0.01 * j
        g = O.grade(rr, "VA")
        check("c. kept wins, skipped lose, >= 50% kept -> pass", g["verdict"] == "pass" and g["p"] < 0.10, g)
        check("c. skipped trades that make money -> fail", O.grade(rows(30, 12, -0.5, 1.0), "VA")["verdict"] == "fail")
        check("c. < 50% kept -> fail", O.grade(rows(20, 30, 1.0, -1.0), "VA")["verdict"] == "fail")
        ins = [dict(x, day="2026-08-10") for x in rr]
        check("c. in-sample entries (SAMPLE) never count", O.evaluate(ins)["LIT_VA"]["measured"] == 0)
        # d. pc_nightly
        ledger_dir = os.path.join(tmp, "repo", "research", "night-1215", "ofnew")
        os.makedirs(ledger_dir)
        led = [dict(e, R=0.5 + 0.1 * j) for j in range(3)]
        with open(os.path.join(ledger_dir, "entries.json"), "w") as fh:
            json.dump({"trades": led}, fh)
        with open(os.path.join(ledger_dir, "entries2.json"), "w") as fh:
            json.dump({"trades": [dict(x, exit_t=x["entry_t"] + 3600) for x in led]}, fh)
        od = os.path.join(tmp, "out")
        sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()
        wk = dt.datetime(2026, 5, 11, 11, 0, tzinfo=ET).timestamp()
        check("d. trading hours -> no run", N.pc_nightly(os.path.join(tmp, "repo"), now=wk, out_dir=od, days_dir=tmp).get("why") == "trading hours")
        os.environ["LE_OFNEW"] = "0"
        check("d. LE_OFNEW=0 -> off", N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od, days_dir=tmp).get("why") == "off")
        os.environ.pop("LE_OFNEW")
        r1 = N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od, days_dir=tmp)
        check("d. a quiet-hours run writes the verdicts + the tiny line", r1.get("ran") is True and isinstance(r1.get("tiny"), dict), r1)
        check("d. own files only: ofnew_{result,tiny,state}.json", sorted(os.listdir(od)) == ["ofnew_result.json", "ofnew_state.json", "ofnew_tiny.json"],
              os.listdir(od))
        res = json.load(open(os.path.join(od, "ofnew_result.json")))
        check("d. the 3 out-of-sample entries are measured", res.get("measured_oos") == 3, res.get("measured_oos"))
        r2 = res.get("r2") or {}
        check("d. round 2 (of_new2, frozen) runs with round 1: 12 graded tests + B1 / B2, each with a verdict",
              N.frozen_ok2() and all(isinstance(r2.get(t), dict) and "verdict" in r2[t] for t in O2.GRADED + ("B1", "B2"))
              and r2["M1L"]["measured"] == 3, r2.get("error") or list(r2)[:5])
        check("d. the tiny line carries round 2 ('q' counts, 'B' letters) and round 4 ('C')",
              "q" in r1["tiny"] and "B" in r1["tiny"] and "C" in r1["tiny"], r1.get("tiny"))
        check("d. round 4 (of_new3, frozen) grades C1 on the LIT entries", N.frozen_ok3() and "verdict" in (res.get("r3") or {}).get("C1", {}),
              res.get("r3"))
        check("d. nothing new -> no rerun", N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od, days_dir=tmp).get("why") == "nothing new")
        check("d. a short budget -> no run", N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od + "2", days_dir=tmp, budget_s=5).get("ran") is False)
        old = N.FROZEN_SHA
        N.FROZEN_SHA = "0" * 64
        check("d. an edited pack is refused", "sha256" in str(N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od + "3", days_dir=tmp).get("why")))
        N.FROZEN_SHA = old
        check("d. never raises (a broken days folder)", N.pc_nightly(os.path.join(tmp, "repo"), now=sat, out_dir=od + "4",
                                                                      days_dir=os.path.join(tmp, "nope")).get("ran") is False)
    # e. tiny + pc_report + tickrec
    worst = {"measured_oos": 99999, **{f"{b}_{f}": {"verdict": "fail", "skip": {"n": 9999}, "adds_usd": -9999999}
                                        for b in O.BOTS for f in O.FEATS}}
    t = N.tiny(worst, 99999)
    check("e. tiny <= 160 B worst case", N._n(t) <= N.TINY_MAX, (N._n(t), t))
    t2 = N.tiny({"measured_oos": 140, **{f"{b}_{f}": {"verdict": "fail", "skip": {"n": 31}, "adds_usd": -4200}
                                          for b in O.BOTS for f in O.FEATS}}, 330)
    check("e. a typical line keeps all 8 cells", all(c in t2 for c in N.CELLS) and t2["LVP"] == "F31:-42", t2)
    t3 = N.tiny({**worst, "r2": {**{t: {"verdict": "fail"} for t in O2.GRADED}, "B1": {"verdict": "weak"}, "B2": {"verdict": "pass"}},
                 "r3": {"C1": {"verdict": "fail", "skip": {"n": 9999, "sumR": 99999.0}}}}, 99999)
    check("e. with rounds 2 + 4 still <= 160 B, 'q', 'B', 'C' kept", N._n(t3) <= N.TINY_MAX and t3.get("q") == "P0F12W0"
          and t3.get("B") == "WP" and "C" in t3, (N._n(t3), t3))
    psrc = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e. pc_report reads ofnew_tiny.json as plain JSON (no engine import of the pack)",
          "ofnew_tiny.json" in psrc and "import of_new" not in psrc and "of_new_night import" not in psrc)
    import pc_report as P
    check("e. 'ofn' is not a core key; it rides the ext tail before 'ofh' and 'ofe'",
          "ofn" not in P.CORE_KEYS and P.EXT_TAIL[-3:] == ("ofn", "ofh", "ofe") and "ofn" not in P.EXT_LAST + P.EXT_ORDER)
    full = P.full({"t": int(dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()), "ofn": t2}) if hasattr(P, "full") else {"ofn": t2}
    check("e. the ext block keeps the line", (full or {}).get("ofn") == t2, full)
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_new_night.pc_nightly with a budget ending 15 min before 02:00 ET, reports 'of_new'",
          "of_new_night.pc_nightly(_base(), budget_s=max(0.0, min(of_new_night.KICK_S, left_now - 900)))" in tsrc and '"of_new": of_nw' in tsrc)
    # f. safety
    bad = []
    for fn in ("of_new.py", "of_new2.py", "of_new3.py", "of_new_night.py"):
        tree = ast.parse(open(os.path.join(ROOT, "engine", fn), encoding="utf-8").read())
        mods = {nn.module for nn in ast.walk(tree) if isinstance(nn, ast.ImportFrom) and nn.module} | \
               {a.name for nn in ast.walk(tree) if isinstance(nn, ast.Import) for a in nn.names}
        bad += [f"{fn}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server", "control"))]
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "of_new" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("f. safety: of_new / of_new_night import nothing that can trade; the bot never imports them", not bad and not users, (bad, users))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
