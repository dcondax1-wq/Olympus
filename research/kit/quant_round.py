"""research/kit/quant_round.py -- reproduce the 12-07 quant round verdicts (66 textbook ideas, 0 passed) with the kit.

    python research/kit/quant_round.py --quant <dir with the lane folders>      # check: published vs kit recompute
    python research/kit/quant_round.py --quant <dir> --write-golden             # refresh research/kit/golden/quant_round_1207.json

The lane outputs (trend/ meanrev/ esnq/ session/ vol/ calendar/ structure/ ml/) were written by the 12-07 harness in the
session scratchpad; the lane write-ups are in research/handoff/2026-12-07/quant/*.md. The quant dir is configurable
(--quant or env KIT_QUANT) because the 2.8 MB of trade files are not committed.

What "reproduce" means here (honest scope):
  1. published(): read every lane's own verdict -> 66 rows, survivors counted with the one kit rule (stats.is_survivor).
  2. recompute(): for every harness-format trade file (structure 6 + ES-NQ 11), rebuild the period table and the deflated
     Sharpe with research.kit.stats on the SAME trades and compare to the published numbers (trades, net $, PF, DSR).
  The simulator itself is pinned against the harness on identical signals in tests/test_research_kit.py.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re

import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # research/ (the repo root has research.py)
from kit import stats as S  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GOLDEN = os.path.join(HERE, "golden", "quant_round_1207.json")
LANES = ["trend", "meanrev", "esnq", "session", "vol", "calendar", "structure", "ml"]
PUBLISHED_TOTAL, PUBLISHED_PASSED = 66, 0          # research/handoff/2026-12-07/quant/FINAL_REPORT.md section 1


def quant_dir(arg: str | None = None) -> str | None:
    q = arg or os.environ.get("KIT_QUANT")
    return q if q and os.path.isdir(q) else None


def _row(lane, var, survivor, stats=None, dsr=None, p_dir=None, p_time=None, src=""):
    per = {}
    for s in stats or []:
        per[s["period"]] = {k: s.get(k) for k in ("trades", "tr_wk", "PF", "net$", "$/mo", "maxDD$")}
    return {"lane": lane, "variant": var, "survivor": bool(survivor), "dsr": dsr, "p_dir": p_dir, "p_time": p_time,
            "periods": per, "source": src}


def _parse_log(path):
    """An ES-NQ lane log: the printed period table + placebo dicts + DSR + SURVIVOR line."""
    txt = open(path, encoding="utf-8").read()
    rows = []
    for line in txt.splitlines():
        m = re.match(r"^(2021-10\.\.2024-12|2025|2026H1|2026Jul-Dec4|ALL)\s+(\d+)\s+([-\d.]+)\s+(\S+)\s+(\S+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", line)
        if m:
            f = lambda v: float(v) if v != "NaN" else None  # noqa: E731
            rows.append({"period": m.group(1), "trades": int(m.group(2)), "tr_wk": f(m.group(3)), "PF": f(m.group(5)),
                         "net$": f(m.group(6)), "$/mo": f(m.group(7)), "maxDD$": f(m.group(8))})
    g = lambda pat: (float(re.search(pat, txt).group(1)) if re.search(pat, txt) else None)  # noqa: E731
    pdir = g(r"placebo direction \{[^}]*'p': ([0-9.]+)")
    ptime = g(r"placebo time \{[^}]*'p': ([0-9.]+)")
    dsr = g(r"'dsr': ([0-9.]+)")
    surv = "SURVIVOR: True" in txt
    return rows, dsr, pdir, ptime, surv


def published(q: str) -> list:
    """The 66 published verdicts, one row each, from the lanes' own output files."""
    out = []
    j = lambda p: json.load(open(os.path.join(q, p), encoding="utf-8"))  # noqa: E731
    for k, v in j("trend/results_all.json").items():
        out.append(_row("trend", k, v["survivor"], v["stats"], v.get("dsr"), v.get("p_dir"), v.get("p_time"), "trend/results_all.json"))
    for p in sorted(glob.glob(os.path.join(q, "meanrev", "res_*.json"))):
        v = json.load(open(p, encoding="utf-8"))
        out.append(_row("meanrev", os.path.basename(p)[4:-5], v["survivor"], v["stats"], v.get("dsr"), v.get("p_dir"),
                        v.get("p_time"), "meanrev/" + os.path.basename(p)))
    for p in sorted(glob.glob(os.path.join(q, "esnq", "log_*.txt"))):
        st, dsr, pdir, ptime, surv = _parse_log(p)
        out.append(_row("esnq", os.path.basename(p)[4:-4], surv, st, dsr, pdir, ptime, "esnq/" + os.path.basename(p)))
    # D3 = RS filter on the live bots' trades (lane_bd3.py): judged as a filter (must add $/month AND cut DD in every period);
    # published verdict REJECTED ("halves net $18.7k -> $8.6k") in FINAL_REPORT.md section 1.
    out.append(_row("esnq", "D3_rs_filter_lit_atlas", False, None, None, None, None, "FINAL_REPORT.md s1 (filter verdict)"))
    for k, v in j("session/results.json").items():
        out.append(_row("session", k, v["survivor"], v["stats"], (v.get("dsr") or {}).get("dsr"),
                        (v.get("placebo_dir") or {}).get("p"), (v.get("placebo_time") or {}).get("p"), "session/results.json"))
    for k, v in j("vol/results.json").items():
        out.append(_row("vol", k, v["survivor"], v.get("stats"), v.get("dsr"), v.get("pdir"), v.get("ptime"), "vol/results.json"))
    for k, v in j("calendar/results.json").items():
        surv = S.is_survivor(v["periods_ok"], v["p_dir"], v["p_time"], v["dsr"])
        out.append(_row("calendar", k, surv, v["stats"], v["dsr"], v["p_dir"], v["p_time"], "calendar/results.json"))
    for f in ("results_P1_W1_F1.json", "results_R1.json", "results_R1_R2_R3.json"):
        for k, v in j("structure/" + f).items():
            out.append(_row("structure", k, v["survivor"], v["stats"], v.get("dsr"), v.get("pdir"), v.get("ptime"), "structure/" + f))
    # ML lane: verdict table in ml/REPORT.md (5 variants, all "NO")
    rep = open(os.path.join(q, "ml", "REPORT.md"), encoding="utf-8").read()
    for line in rep.splitlines():
        m = re.match(r"^\| (A1|A2|C|B1|B2) ([^|]+)\|.*\| (YES|NO) \|$", line)
        if m:
            out.append(_row("ml", m.group(1) + " " + m.group(2).strip(), m.group(3) == "YES", None, None, None, None, "ml/REPORT.md"))
    return out


def recompute(q: str, days=None) -> list:
    """Kit stats + DSR on the SAME trade files vs the published numbers. Returns one dict per compared variant."""
    pub = {(r["lane"], r["variant"]): r for r in published(q)}
    files = [("structure", os.path.basename(p)[7:-4], p) for p in sorted(glob.glob(os.path.join(q, "structure", "trades_*.csv")))]
    files += [("esnq", os.path.basename(p)[7:-4], p) for p in sorted(glob.glob(os.path.join(q, "esnq", "trades_*.csv")))
              if os.path.basename(p)[7:-4] in {r[1] for r in pub if r[0] == "esnq"}]
    nv = {"structure": 6, "esnq": 12}
    res = []
    for lane, var, p in files:
        tr = pd.read_csv(p)
        tr["day"] = pd.to_datetime(tr["day"])
        st = S.stats(tr)
        dsr = S.deflated_sharpe(S.daily(tr, days=days), nv[lane]).get("dsr")
        want = pub[(lane, var)]
        diffs = []
        for per, w in want["periods"].items():
            got = st.loc[per]
            for k in ("trades", "net$", "PF"):
                a, b = w.get(k), got[k]
                if a is None or (isinstance(b, float) and b != b):
                    continue
                if abs(float(a) - float(b)) > (0.011 if k == "PF" else 0.5):
                    diffs.append(f"{per} {k} published {a} kit {b}")
        if want["dsr"] is not None and dsr is not None and abs(want["dsr"] - dsr) > 0.002:
            diffs.append(f"DSR published {want['dsr']} kit {dsr}")
        res.append({"lane": lane, "variant": var, "survivor_published": want["survivor"],
                    "survivor_kit_periods": bool(st.attrs["survivor_periods"]), "dsr_published": want["dsr"], "dsr_kit": dsr,
                    "diffs": diffs})
    return res


def summary(rows) -> dict:
    by = {}
    for r in rows:
        b = by.setdefault(r["lane"], [0, 0])
        b[0] += 1
        b[1] += int(r["survivor"])
    return {"total": len(rows), "passed": sum(r["survivor"] for r in rows), "by_lane": by}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant")
    ap.add_argument("--write-golden", action="store_true")
    a = ap.parse_args(argv)
    q = quant_dir(a.quant)
    if not q:
        g = json.load(open(GOLDEN, encoding="utf-8"))
        print(f"no quant dir: golden {g['summary']}")
        return 0
    rows = published(q)
    sm = summary(rows)
    print(f"published: {sm['passed']} of {sm['total']} passed; by lane {sm['by_lane']}")
    rc = recompute(q)
    bad = [r for r in rc if r["diffs"]]
    for r in rc:
        print(f"  {r['lane']:9s} {r['variant']:22s} survivor pub {r['survivor_published']!s:5s} kit-periods "
              f"{r['survivor_kit_periods']!s:5s} DSR pub {r['dsr_published']} kit {r['dsr_kit']} {'; '.join(r['diffs']) or 'MATCH'}")
    print(f"recomputed {len(rc)} variants from their trade files with the kit: {len(rc) - len(bad)} match, {len(bad)} differ")
    if a.write_golden:
        os.makedirs(os.path.dirname(GOLDEN), exist_ok=True)
        json.dump({"asof": "2026-12-07", "source": "12-07 quant round lane outputs (scratchpad quant/), harness 12-07",
                   "summary": sm, "recompute": {"compared": len(rc), "matched": len(rc) - len(bad)}, "rows": rows},
                  open(GOLDEN, "w", encoding="utf-8"), indent=1)
        print("wrote", GOLDEN)
    ok = sm["total"] == PUBLISHED_TOTAL and sm["passed"] == PUBLISHED_PASSED and not bad
    print("REPRODUCED 0 of 66" if ok else "NOT REPRODUCED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
