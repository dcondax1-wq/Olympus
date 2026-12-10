"""AEGIS lane `regime`, round 4 (PREREG4.md, committed before this ran). PAPER RESEARCH ONLY; writes results4.json here.

    python -X utf8 research/aegis/regime/run_round4.py [--pc-days DIR]

1. Every ATLAS live entry fill in the cloud, attributed to a member by the identity-checked replay, in ticks worse than the
   backtest's own fill; 2. ATLAS re-run under five cost cases; 3. the small-stop rule (SKIP / HALF under X points).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import gzip
import json
import math
import os
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_round2 as R2  # noqa: E402

import numpy as np  # noqa: E402

from tools import runlib as rl  # noqa: E402

RG, AR, LR = R2.RG, R2.AR, R2.LR
REPO = R2.REPO
NY = ZoneInfo("America/New_York")
TICK, PV, COMM = AR.TICK, AR.PV, AR.COMM
SPANS = {"Jan-Jun 2026": ("2026-01-01", "2026-06-30"), "Jul-Dec 3 2026": ("2026-07-01", "2026-12-31"),
         "2026": ("2026-01-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31")}
MEMBERS = ("EMA", "MD", "SR")
ACCT = {"ATLAS funded": "ATLAS funded 25K", "ATLAS funded 25K": "ATLAS funded 25K", "Rapid 25K eval": "Rapid 25K",
        "Rapid 25K": "Rapid 25K", "50K eval": "Builder 50K (LIT+ATLAS)", "Zlarior 50K": "Builder 50K (LIT+ATLAS)",
        "25K #2 eval": "Builder 25K #2 (LIT+ATLAS)", "Zlarior 25K #2": "Builder 25K #2 (LIT+ATLAS)"}


def git_json(path):
    return json.loads(subprocess.run(["git", "-C", REPO, "show", f"HEAD:{path}"], capture_output=True, check=True).stdout)


def et_min(ts):
    return dt.datetime.fromtimestamp(int(ts), NY).strftime("%Y-%m-%d %H:%M")


# ================================================================================================ 1. fills
def fills(TV, U0, pc_days):
    idx = {}
    for k in MEMBERS:
        for t in TV[k]:
            idx.setdefault(et_min(t["entry_t"]), []).append((k, t))
    lit_min = {et_min(u["entry_t"]) for u in U0}
    out, notes = [], []

    def add(minute, member, model, fill, d, q, acct, src, ticks=None):
        tk = round((fill - model) * d / TICK, 2) if ticks is None else float(ticks)
        out.append({"minute": minute, "member": member, "model": model, "fill": fill, "dir": d, "micros": int(q),
                    "account": acct, "ticks": tk, "src": src})

    def match(minute, d):
        c = [(k, t) for k, t in idx.get(minute, []) if int(t["dir"]) == int(d)]
        if minute in lit_min or len(c) != 1:
            return None
        return c[0]

    # A) Nov 6-20 forensics (PC day folders)
    fo = git_json("research/atlasfill/forensics.json")
    tj = git_json("tools/web_public/trading/trades.json")
    live = [t for t in tj["trades"] if t.get("src") == "live"]
    for f in fo["fills"]:
        if f["bot"] != "ATLAS":
            continue
        d = -1 if f["side"] == "sell" else 1
        cand = [(k, t) for k in MEMBERS for t in TV[k] if t["day"] == f["day"] and abs(t["entry"] - f["intended"]) < 1e-6]
        assert len(cand) == 1, f
        k, t = cand[0]
        acct = next((ACCT.get(x["an"], x["an"]) for x in live if et_min(x["t"]) == et_min(t["entry_t"]) and x["bot"] == "ATLAS"), "not named")
        add(et_min(t["entry_t"]), k, t["entry"], f["filled"], d, f["qty"], acct, "research/atlasfill/forensics.json", f["ticks_vs_model"])
    # B) trades.json live rows (ledger fill_px): Dec 2 and anything not in A
    seen = {(x["minute"], x["account"]) for x in out}
    for x in live:
        m = et_min(x["t"])
        d = 1 if x["side"] == "LONG" else -1
        mt = match(m, d)
        acct = ACCT.get(x["an"], x["an"])
        if mt is None or (m, acct) in seen:
            continue
        add(m, mt[0], mt[1]["entry"], float(x["e"]), d, x["q"], acct, "tools/web_public/trading/trades.json")
        seen.add((m, acct))
    # C) PC status 'at' rows, D) the PC's fill check 'fq'
    rf = git_json("research/fastentry-2026-12-02/recent_fills.json")
    for r in rf["at_rows"]:
        m, d = r["when_et"], int(r["dir"])
        mt = match(m, d)
        acct = ACCT.get(r["account"], r["account"])
        if mt is None:
            notes.append(f"at {m} {acct}: not an ATLAS minute (LIT or no replay trade)")
            continue
        prev = next((x for x in out if x["minute"] == m and x["account"] == acct), None)
        if prev is not None:
            if abs(prev["fill"] - float(r["fill"])) > 1e-6:
                notes.append(f"at {m} {acct}: status fill {r['fill']} vs ledger {prev['fill']} (ledger kept)")
            continue
        add(m, mt[0], mt[1]["entry"], float(r["fill"]), d, r["micros"], acct, "research/fastentry-2026-12-02/recent_fills.json at_rows")
    for r in rf["pc_fill_checks"]:
        m, d = r["when_et"], int(r["dir"])
        mt = match(m, d)
        if mt is None:
            notes.append(f"fq {m} {r['bot_key']}: not an ATLAS minute")
            continue
        dup = next((x for x in out if x["minute"] == m and x["micros"] == int(r["micros"])
                    and abs(x["ticks"] - float(r["entry_slip_ticks_vs_plan"])) <= 0.5), None)
        if dup is not None:
            continue
        add(m, mt[0], mt[1]["entry"], mt[1]["entry"] + d * TICK * float(r["entry_slip_ticks_vs_plan"]), d, r["micros"],
            "not named", "research/fastentry-2026-12-02/recent_fills.json pc_fill_checks", r["entry_slip_ticks_vs_plan"])
    # cross-check A against the PC day folders on this machine (read-only)
    xc = []
    for f in sorted(glob.glob(os.path.join(pc_days, "*", "trades.jsonl.gz"))) if pc_days else []:
        for line in gzip.open(f, "rt", encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("bot") == "atlas" and r.get("mode") == "live" and r.get("entry") and (r.get("result") or {}).get("legs"):
                lg = r["result"]["legs"][0]
                d = -1 if str(r.get("side")).lower() == "sell" else 1
                tk = round((float(lg["fill_px"]) - float(r["entry"])) * d / TICK, 2)
                m = et_min(r["entry_t"])
                fx = next((x for x in out if x["minute"] == m and x["src"].startswith("research/atlasfill")), None)
                xc.append({"minute": m, "ticks": tk, "forensics": fx["ticks"] if fx else None, "stop_order_at_model_stop": lg.get("stop") == r.get("stop")})
    out.sort(key=lambda x: (x["minute"], x["account"]))
    return out, notes, xc


def fill_stats(F):
    v = np.array([x["ticks"] for x in F], float)
    w = np.array([x["micros"] for x in F], float)
    by = collections.defaultdict(list)
    for x in F:
        by[x["minute"]].append(x)
    sig = []
    for m, xs in sorted(by.items()):
        sig.append({"minute": m, "member": xs[0]["member"], "fills": len(xs), "micros": int(sum(x["micros"] for x in xs)),
                    "ticks": round(sum(x["ticks"] * x["micros"] for x in xs) / sum(x["micros"] for x in xs), 2)})
    s = np.array([x["ticks"] for x in sig], float)

    def d(a):
        return {"n": int(len(a)), "median": round(float(np.median(a)), 2), "mean": round(float(a.mean()), 2),
                "p90": round(float(np.percentile(a, 90)), 2), "sd": round(float(a.std(ddof=1)), 2) if len(a) > 1 else None}
    early = [x["ticks"] for x in sig if x["minute"] < "2026-11-25"]
    late = [x["ticks"] for x in sig if x["minute"] >= "2026-11-25"]
    out = {"per_fill": {**d(v), "micro_weighted_mean": round(float((v * w).sum() / w.sum()), 2), "micros": int(w.sum())},
           "per_signal": d(s), "signals": sig,
           "nov6_20_signals": d(np.array(early)) if early else None, "nov27_dec2_signals": d(np.array(late)) if late else None,
           "by_member": {k: d(np.array([x["ticks"] for x in sig if x["member"] == k])) for k in MEMBERS if any(x["member"] == k for x in sig)}}
    ps = out["per_signal"]
    out["per_signal"]["mean_ci95"] = [round(ps["mean"] - 1.96 * ps["sd"] / math.sqrt(ps["n"]), 2),
                                      round(ps["mean"] + 1.96 * ps["sd"] / math.sqrt(ps["n"]), 2)]
    return out


# ================================================================================================ 2. cost cases
def base_rows(TV):
    """Per ATLAS trade: day, member, risk pts, micros, gross $ (backtest fills, 1 tick), market-exit share, worst pts."""
    R = []
    for k in MEMBERS:
        for t in TV[k]:
            u = AR.usd500(t)
            if u is None:
                continue
            q = int(t.get("q") or R2.q500(t))
            mkt = float(t.get("mkt_share", 1.0))
            gross = u + PV * q * (AR.ENTRY_X + mkt * AR.EXIT_X) + q * COMM
            R.append({"day": t["day"], "m": k, "risk": float(t["risk"]), "q": q, "gross1": gross / q, "mkt": mkt,
                      "worst": float(t["worst"]), "entry_t": int(t["entry_t"])})
    R.sort(key=lambda r: (r["day"], r["entry_t"]))
    return R


def priced(R, ein, eout, q_of=None):
    out = []
    for r in R:
        q = r["q"] if q_of is None else q_of(r)
        if q <= 0:
            continue
        pnl = q * r["gross1"] - q * COMM - PV * q * TICK * (ein + r["mkt"] * eout)
        low = min(0.0, pnl, PV * q * (r["worst"] - ein * TICK) - q * COMM)
        out.append({"day": r["day"], "m": r["m"], "pnl": pnl, "low": low, "q": q, "risk": r["risk"]})
    return out


def stats(T, sess, spans=SPANS):
    o = {}
    for nm, (a, b) in spans.items():
        S = [x for x in sess if a <= x <= b]
        tt = [t for t in T if a <= t["day"] <= b]
        p = np.array([t["pnl"] for t in tt]) if tt else np.zeros(0)
        byd = collections.defaultdict(float)
        for t in tt:
            byd[t["day"]] += t["pnl"]
        dp = np.array([byd.get(x, 0.0) for x in S])
        eq = np.cumsum(dp)
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        gl = -p[p < 0].sum()
        ev = rl.eval_speed(rl.days_of(tt, S)) if nm != "2026" else {"p10": None, "f10": None}
        o[nm] = {"n": len(tt), "tpw": round(len(tt) / (len(S) / 5), 2), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None,
                 "net": round(float(p.sum())), "per_month": round(float(p.sum()) / (len(S) / 21)), "max_dd": round(dd),
                 "p10": ev["p10"], "f10": ev["f10"]}
    return o


# ================================================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pc-days", default="")
    a = ap.parse_args()
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    U0 = LR.units(None)
    TV, sess, bad = R2.atlas_trades(say)
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "prereg": "PREREG4.md",
                    "atlas_identity_mismatches": bad, "sessions": [sess[0], sess[-1], len(sess)], "spans": SPANS,
                    "costs_now": {"entry_ticks_total": AR.ENTRY_X / TICK + 1, "exit_ticks_total": AR.EXIT_X / TICK + 1, "comm": COMM}}}

    # ---------------- 1
    F, notes, xc = fills(TV, U0, a.pc_days)
    FS = fill_stats(F)
    res["fills"], res["fill_notes"], res["fill_crosscheck_pc_days"], res["fill_stats"] = F, notes, xc, FS
    res["exit_fills"] = {"measured": 0, "why": "the ledger books exits at the model's prices (research/atlasfill/forensics.json "
                         "'rests_on'); NinjaTrader's exit order prices (logs/exec_audit/orders.jsonl) stay on the PC"}
    say(f"fills {len(F)}: per fill {FS['per_fill']}, per signal {FS['per_signal']}")

    # ---------------- 2
    ps = FS["per_signal"]
    CASES = {"current (12 in / 10 out)": (AR.ENTRY_X / TICK, AR.EXIT_X / TICK), "LIT rule (1 in / 2 out)": (0.0, 1.0),
             "measured median": (ps["median"], 1.0), "measured mean (honest)": (ps["mean"], 1.0),
             "honest low (95% band)": (max(0.0, ps["mean_ci95"][0]), 1.0), "honest high (95% band)": (ps["mean_ci95"][1], 1.0),
             "measured P90 (stress)": (ps["p90"], AR.EXIT_X / TICK)}
    R = base_rows(TV)
    res["cases"] = {}
    for cn, (ein, eout) in CASES.items():
        T = priced(R, ein, eout)
        res["cases"][cn] = {"extra_ticks": [round(ein, 2), round(eout, 2)],
                            "ATLAS": stats(T, sess), **{k: stats([t for t in T if t["m"] == k], sess) for k in MEMBERS}}
        say(f"{cn}: ATLAS " + json.dumps({sp: res['cases'][cn]['ATLAS'][sp]['net'] for sp in SPANS}))

    # ---------------- 3
    HON = CASES["measured mean (honest)"]
    CUR = CASES["current (12 in / 10 out)"]
    VAR = {f"{fam} < {x} pts": (fam, x) for fam in ("SKIP", "HALF") for x in (15, 20, 25, 30)}

    def q_rule(fam, x):
        return lambda r: r["q"] if r["risk"] >= x else (0 if fam == "SKIP" else max(1, r["q"] // 2))
    chk = [x for x in sess if x >= "2026-07-01" or "2021-11-01" <= x <= "2025-12-31"]
    base = {c: stats(priced(R, *CASES[c]), sess) for c in ("measured mean (honest)", "current (12 in / 10 out)")}
    res["rule"] = {"base": base, "variants": {}}
    T0h = priced(R, *HON)
    for vn, (fam, x) in VAR.items():
        o = {}
        for c, cc in (("measured mean (honest)", HON), ("current (12 in / 10 out)", CUR)):
            T = priced(R, *cc, q_of=q_rule(fam, x))
            o[c] = stats(T, sess)
        Th = priced(R, *HON, q_of=q_rule(fam, x))
        diff = RG.daily([{"day": t["day"], "pnl": t["pnl"]} for t in Th], chk) - RG.daily([{"day": t["day"], "pnl": t["pnl"]} for t in T0h], chk)
        o["perm_p"] = round(AR.perm_p(diff), 4)
        aff = [r for r in R if r["risk"] < x]
        o["affected"] = {}
        for sp, (a_, b_) in SPANS.items():
            g = [r for r in aff if a_ <= r["day"] <= b_]
            pb = sum(t["pnl"] for t in priced(g, *HON))
            pa = sum(t["pnl"] for t in priced(g, *HON, q_of=q_rule(fam, x)))
            o["affected"][sp] = {"n": len(g), "usd_before": round(pb), "usd_after": round(pa), "change": round(pa - pb)}
        res["rule"]["variants"][vn] = o
        say(f"{vn}: honest " + json.dumps({sp: (o['measured mean (honest)'][sp]['n'], o['measured mean (honest)'][sp]['net']) for sp in SPANS})
            + f" p {o['perm_p']}")
    hb = base["measured mean (honest)"]
    pick = max(VAR, key=lambda v: res["rule"]["variants"][v]["measured mean (honest)"]["Jan-Jun 2026"]["net"])
    ps_sorted = sorted(VAR, key=lambda v: res["rule"]["variants"][v]["perm_p"])
    m = len(ps_sorted)
    holm, run = {}, 0.0
    for i, v in enumerate(ps_sorted):
        run = max(run, min(1.0, (m - i) * res["rule"]["variants"][v]["perm_p"]))
        holm[v] = round(run, 4)
    s = res["rule"]["variants"][pick]["measured mean (honest)"]
    H1, H2, OLD = "Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25"
    g = {"0_beats_base_jan_jun": s[H1]["net"] > hb[H1]["net"],
         "1_net_up_all_three": all(s[sp]["net"] > hb[sp]["net"] for sp in (H1, H2, OLD)),
         "2_pf_not_lower_2026": all((s[sp]["pf"] or 0) >= (hb[sp]["pf"] or 0) for sp in (H1, H2)),
         "3_dd_2021_25_not_worse": s[OLD]["max_dd"] >= hb[OLD]["max_dd"],
         "4_two_per_week": all(s[sp]["tpw"] >= 2.0 for sp in (H1, H2)),
         "5_eval_50k": all(s[sp]["p10"] >= hb[sp]["p10"] - 2.0 and s[sp]["f10"] <= hb[sp]["f10"] + 2.0 for sp in (H1, H2)),
         "6_holm_p": holm[pick] < 0.05}
    verdict = ("REJECT" if not g["0_beats_base_jan_jun"] else
               "CANDIDATE" if all(g.values()) else
               "KEEP TESTING" if all(v for k, v in g.items() if k != "6_holm_p") else "REJECT")
    res["rule"].update({"pick": pick, "holm": holm, "gates": g, "verdict": verdict})
    say(f"pick {pick}: {verdict} gates {g}")
    with open(os.path.join(HERE, "results4.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    say("wrote results4.json")


if __name__ == "__main__":
    main()
