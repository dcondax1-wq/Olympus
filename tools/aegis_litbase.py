"""AEGIS litbase: is LIT's 2026 edge real or a 1m-data / tuning artifact? (Doc 1 section 3, research only)

Pre-registered plan: research/aegis/litbase/PREREG.md (committed before the first run). Wraps engine/lit.py through
tools/lit_final.run (the path that builds run lit_live); no engine file and no live_model*.json is edited.

  L1   live_model_lit.json "lit" as is (1m fills on days with full 1m coverage = 2026, 5m elsewhere)
  L5   the same params on 5m bars only, every period (cisd1m 22 -> 4 five-minute bars, the engine's n//5)
  L1n  L1 without the 15-minute check (that check only acts on 1m bars)
  entry delay: engine research option entry_delay (n executor bars late; a stop/target touch in between = no trade)

Costs: $1.90 a micro round trip (engine trades carry $1.40: the extra $0.50 x micros is subtracted) + the engine's 1 tick
on market entries and stop / BE / time / EOD exits. Size: the LIT size rule ($800 up to a 20-pt stop, weekly stop).

    python -X utf8 tools/aegis_litbase.py            # all runs -> research/aegis/litbase/*.json|csv + web json
    python -X utf8 tools/aegis_litbase.py --ltf NQNT [--tol 1.0]
        # DATA_REQUEST.md validation: also load data/ltf/NQNT_1m.csv (NinjaTrader 1m history, 2021-25) as true 1m bars, at
        # runtime only (engine/data.py LTF_EXTRA is not edited); --tol = the live loop's rebuild tolerance (LIVE_TOL_1M 1.0)
        # instead of the exact research rule. Writes research/aegis/litbase/nt_<name>[_tol<x>]/, never the web json.
1 CPU process, ~30 s (~10 s once the candidate cache in research/runs/_cache exists), < 1 MB written.
Needs research/runs/baseline.json and lit_live.json (sparse checkouts: git sparse-checkout add /research/runs/baseline.json ...).
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import lit  # noqa: E402
from tools import lit_final as F  # noqa: E402
from tools import runlib as rl  # noqa: E402

OUTD = os.path.join(ROOT, "research", "aegis", "litbase")
OUT = OUTD                       # where main() writes (a sub-folder for the --ltf validation runs)
LTF_ADD = sys.argv[sys.argv.index("--ltf") + 1] if "--ltf" in sys.argv else None
TOL = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else None
if LTF_ADD:
    from engine import data as _ED
    _ED.LTF_EXTRA = {**_ED.LTF_EXTRA, "NQ": list(_ED.LTF_EXTRA.get("NQ", [])) + [LTF_ADD]}
    OUT = os.path.join(OUTD, f"nt_{LTF_ADD}" + (f"_tol{TOL:g}" if TOL is not None else ""))
if TOL is not None:
    _bars_1m = lit.bars_1m
    lit.bars_1m = lambda M, **k: _bars_1m(M, **{"tol": TOL, **k})
WEB = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "litbase.json")
COMM = 1.90                      # MFFU MNQ round trip per micro (owner's real cost)
TICK_USD = lit.SLIP * lit.PV     # 1 tick of slippage per micro = $0.50
LIVE = json.load(open(os.path.join(ROOT, "live_model_lit.json"), encoding="utf-8"))["lit"]
P_L1 = {**lit.DEFAULTS, **LIVE}
P_L5 = {**P_L1, "tf": "5m"}
P_L1N = {**P_L1, "t_check": None}

PERIODS = [  # name, first day, last day (inclusive, trading-day labels)
    ("2021 (Nov-Dec)", "2021-01-01", "2021-12-31"),
    ("2022", "2022-01-01", "2022-12-31"),
    ("2023", "2023-01-01", "2023-12-31"),
    ("2024", "2024-01-01", "2024-12-31"),
    ("2025", "2025-01-01", "2025-12-31"),
    ("2026 H1 (tuned)", "2026-01-01", "2026-06-30"),
    ("2026 Jul-Oct 16 (check)", "2026-07-01", "2026-10-16"),
    ("2026 Oct 17-Dec 3 (new)", "2026-10-17", "2026-12-31"),
]
ROLLUPS = [("2021-25", "2021-01-01", "2025-12-31"), ("2026 all", "2026-01-01", "2026-12-31"),
           ("2026 out-of-sample", "2026-07-01", "2026-12-31")]
EXIT_SLIP = {"STOP", "BE", "EOD", "CUT_T15", "TX"}


# ------------------------------------------------------------------------------------------------ data + runs
M, C = F.market(P_L1["ref"], P_L1["extra_boxes"])
SESS = sorted(set(F.SESS) | {str(d) for d, _s, _e in M.days if str(d) > F.SESS[-1]})   # baseline sessions + days after Oct 16


def run(P):
    """Trades of P plus every setup sent to the executor (signals) with its fill or None."""
    sig = []
    orig = lit.simulate_x

    def spy(M_, B, cand, entry_px, tgt, stop, P_, live=False):
        t = orig(M_, B, cand, entry_px, tgt, stop, P_, live=live)
        sig.append({"day": cand["day"], "t0": int(M_.t[cand["entry_i"]]), "dir": cand["dir"], "tf": B.secs // 60,
                    "filled": t is not None, "entry_t": t["entry_t"] if t else None,
                    "why": None if t is not None else why_none(M_, B, cand, entry_px, tgt, stop, P_)})
        return t
    lit.simulate_x = spy
    try:
        T = F.run(P, sessions=SESS)
    finally:
        lit.simulate_x = orig
    out = []
    for t in T:                               # $1.40 -> $1.90 a micro (exact: commission is linear in micros)
        x = dict(t)
        q = t["qty"]
        x["pnl"] = round(t["pnl"] - (COMM - lit.COMM) * q, 2)
        x["low"] = round(min(t["low"] - (COMM - lit.COMM) * q, x["pnl"]), 2)
        x["cost"] = round(COMM * q + TICK_USD * q * (1 + (t["exit"] in EXIT_SLIP)), 2)
        x["r"] = round(x["pnl"] / (t["risk_pts"] * lit.PV * q), 3)
        x["tgt_pts"] = round(abs(t["target_px"] - t["entry_px"]), 2)
        out.append(x)
    return out, sig


def why_none(M, B, cand, entry_px, tgt, stop, P):
    """Why simulate_x returned no trade: the same walk as engine/lit.simulate_x (non-live, CISD entry, cisd_nth 1, no mkt / fills /
    entry_delay), reporting where it stopped instead of a fill. Diagnostic only."""
    d = cand["dir"]
    hi_d, lo_d, c_d, o_d = B.dirs(d)
    t0 = int(M.t[cand["entry_i"]])
    k = int(np.searchsorted(B.t, t0))
    s_day = int(M.day_of[cand["entry_i"]])
    if k >= B.n:
        return "no bars"
    cis = P.get("cisd1m")
    if cis and B.secs == 300:
        cis = max(1, cis // 5)
    tgt_cancel = entry_px + tgt[1] if tgt[0] == "pts" else tgt[1]
    tapped = None
    while k < B.n:
        if B.day[k] != s_day or lit._late(B.mod[k], P["flat_mod"], bool(P.get("all_hours"))):
            return "day ended first"
        if tapped is None and B.t[k] >= t0 + P["wait"] * 300:
            return "limit never tapped in time"
        if lo_d[k] <= stop:
            return "sweep extreme broke before a confirmation" if tapped is not None or lo_d[k] <= entry_px else "sweep extreme broke before the tap"
        if tapped is None and lo_d[k] <= entry_px:
            tapped = k
        if tapped is None and hi_d[k] >= tgt_cancel:
            return "price reached the target before the tap"
        if tapped is not None:
            if k - tapped > cis:
                return "no CISD close in the window"
            lowk = tapped + int(np.argmin(lo_d[tapped:k + 1]))
            cz = lit._cisd_level(c_d, o_d, lowk)
            if cz is not None and k > lowk and c_d[k] > cz[0]:
                if not (k + 1 < B.n and B.day[k + 1] == s_day):
                    return "day ended first"
                return "confirmed, but the fill left < 1.5R to the target (or no size)"
        k += 1
    return "data ended"


def stats(T, sig, a, z):
    ss = [d for d in SESS if a <= d <= z]
    TT = [t for t in T if a <= t["day"] <= z]
    SS = [s for s in sig if a <= s["day"] <= z]
    o = {"sessions": len(ss), "signals": len(SS), "signal_days": len({s["day"] for s in SS}), "trades": len(TT)}
    o["fill_pct"] = round(100 * len(TT) / len(SS), 1) if SS else None
    o["tpw"] = round(len(TT) / (len(ss) / 5), 2) if ss else None
    o["tf1m_pct"] = round(100 * sum(1 for t in TT if t.get("tf") == 1) / len(TT)) if TT else None
    if not TT:
        return o
    p = np.array([t["pnl"] for t in TT])
    gl = -p[p < 0].sum()
    days = rl.days_of(TT, ss)
    eq = np.cumsum([d["pnl"] for d in days])
    lows = np.array([d["low"] for d in days])
    prev = np.r_[0.0, eq[:-1]]
    peak = np.maximum.accumulate(np.r_[0.0, eq])[:-1]
    dd = float(min(0.0, (prev + lows - peak).min(), (eq - np.maximum(peak, eq)).min()))
    t0s = {(s["day"], s["entry_t"]): s["t0"] for s in SS if s["filled"]}
    delay = [(t["entry_t"] - t0s[(t["day"], t["entry_t"])]) / 60 for t in TT if (t["day"], t["entry_t"]) in t0s]
    ev = rl.eval_speed(days) if len(days) >= 10 else {}
    o.update({
        "win_pct": round(100 * float((p > 0).mean()), 1), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None,
        "net": round(float(p.sum())), "per_month": round(float(p.sum()) / (len(ss) / 21)), "max_dd": round(dd),
        "avg_r": round(float(np.mean([t["r"] for t in TT])), 3), "exp_trade": round(float(p.mean())),
        "stop_pts_med": round(float(np.median([t["risk_pts"] for t in TT])), 1),
        "tgt_pts_med": round(float(np.median([t["tgt_pts"] for t in TT])), 1),
        "tgt_r_med": round(float(np.median([t["tgt_pts"] / t["risk_pts"] for t in TT])), 2),
        "mfe_r": round(float(np.mean([t["mfe"] for t in TT])), 2), "mae_r": round(float(np.mean([t["mae"] for t in TT])), 2),
        "qty_med": int(np.median([t["qty"] for t in TT])),
        "cost_trade": round(float(np.mean([t["cost"] for t in TT]))),
        "cost_r": round(float(np.mean([t["cost"] / t["risk_usd"] for t in TT])), 3),
        "entry_min_med": round(float(np.median(delay)), 1) if delay else None,
        "exits": dict(collections.Counter(t["exit"] for t in TT)),
        "eval_p10": ev.get("p10"), "eval_f10": ev.get("f10"), "eval_pass_med": ev.get("pass_med"),
    })
    return o


def table(T, sig):
    return {nm: stats(T, sig, a, z) for nm, a, z in PERIODS + ROLLUPS}


# ------------------------------------------------------------------------------------------------ matched 2026 days
def matched(T1, T5, sig1=None, sig5=None):
    a1 = {t["day"]: t for t in T1 if t["day"] >= "2026-01-01"}
    a5 = {t["day"]: t for t in T5 if t["day"] >= "2026-01-01"}
    rows, both = [], []
    for d in sorted(set(a1) | set(a5)):
        x, y = a1.get(d), a5.get(d)
        rows.append({"day": d, "l1_dir": x and x["dir"], "l1_entry_t": x and x["entry_t"], "l1_entry": x and x["entry_px"],
                     "l1_stop_pts": x and x["risk_pts"], "l1_exit": x and x["exit"], "l1_r": x and x["r"], "l1_pnl": x and x["pnl"],
                     "l5_dir": y and y["dir"], "l5_entry_t": y and y["entry_t"], "l5_entry": y and y["entry_px"],
                     "l5_stop_pts": y and y["risk_pts"], "l5_exit": y and y["exit"], "l5_r": y and y["r"], "l5_pnl": y and y["pnl"]})
        if x and y and x["dir"] == y["dir"] and x["stop_px"] == y["stop_px"]:
            both.append((x, y))
    only1 = [a1[d] for d in a1 if d not in a5]
    only5 = [a5[d] for d in a5 if d not in a1]
    diff_setup = [(a1[d], a5[d]) for d in a1 if d in a5 and (a1[d]["dir"] != a5[d]["dir"] or a1[d]["stop_px"] != a5[d]["stop_px"])]
    adv = [(y["entry_px"] - x["entry_px"]) * x["dir"] for x, y in both]       # + = the 1m entry was better (cheaper long)
    lag = [(y["entry_t"] - x["entry_t"]) / 60 for x, y in both]                 # + = the 5m entry came later
    s = {
        "same_setup_days": len(both), "only_1m_days": len(only1), "only_5m_days": len(only5), "other_setup_days": len(diff_setup),
        "entry_better_pts_med": round(float(np.median(adv)), 2) if adv else None,
        "entry_better_pts_mean": round(float(np.mean(adv)), 2) if adv else None,
        "entry_better_r_mean": round(float(np.mean([a / x["risk_pts"] for a, (x, _y) in zip(adv, both)])), 3) if adv else None,
        "entry_later_min_med": round(float(np.median(lag)), 1) if lag else None,
        "stop_pts_med_1m": round(float(np.median([x["risk_pts"] for x, _ in both])), 1) if both else None,
        "stop_pts_med_5m": round(float(np.median([y["risk_pts"] for _, y in both])), 1) if both else None,
        "same_exit_pct": round(100 * sum(1 for x, y in both if x["exit"] == y["exit"]) / len(both), 1) if both else None,
        "r_same_setup_1m": round(sum(x["r"] for x, _ in both), 2), "r_same_setup_5m": round(sum(y["r"] for _, y in both), 2),
        "pnl_same_setup_1m": round(sum(x["pnl"] for x, _ in both)), "pnl_same_setup_5m": round(sum(y["pnl"] for _, y in both)),
        "pnl_only_1m": round(sum(t["pnl"] for t in only1)), "pnl_only_5m": round(sum(t["pnl"] for t in only5)),
        "r_only_1m": round(sum(t["r"] for t in only1), 2), "r_only_5m": round(sum(t["r"] for t in only5), 2),
        "pnl_other_1m": round(sum(x["pnl"] for x, _ in diff_setup)), "pnl_other_5m": round(sum(y["pnl"] for _, y in diff_setup)),
        "exits_same_setup_1m": dict(collections.Counter(x["exit"] for x, _ in both)),
        "exits_same_setup_5m": dict(collections.Counter(y["exit"] for _, y in both)),
    }
    if sig1 is not None and sig5 is not None:
        # the only-1m days: what happened to the SAME setup (same day, same signal bar, same side) on the 5m executor
        t0_1 = {(x["day"], x["entry_t"]): (x["t0"], x["dir"]) for x in sig1 if x["filled"]}
        s5 = {(x["day"], x["t0"], x["dir"]): x for x in sig5}
        why = collections.Counter()
        why_pnl = collections.defaultdict(float)
        for t in only1:
            k = t0_1.get((t["day"], t["entry_t"]))
            x = s5.get((t["day"], k[0], k[1])) if k else None
            r_ = "setup not sent on 5m (an earlier 5m trade or setup that day)" if x is None else (x["why"] or "filled on 5m (other day key)")
            why[r_] += 1
            why_pnl[r_] += t["pnl"]
        s["only_1m_why_5m_missed"] = {k: {"n": v, "pnl_1m": round(why_pnl[k])} for k, v in why.most_common()}
        w5 = collections.Counter(x["why"] for x in sig5 if not x["filled"] and x["day"] >= "2026-01-01")
        w5h = collections.Counter(x["why"] for x in sig5 if not x["filled"] and "2021-01-01" <= x["day"] <= "2025-12-31")
        w1 = collections.Counter(x["why"] for x in sig1 if not x["filled"] and x["day"] >= "2026-01-01")
        s["no_fill_reasons"] = {"L1 2026": dict(w1.most_common()), "L5 2026": dict(w5.most_common()), "L5 2021-25": dict(w5h.most_common())}
    return s, rows


# ------------------------------------------------------------------------------------------------ uncertainty
RNG = np.random.default_rng(20261210)
NBOOT = 2000


def paired(Ta, Tb, a, z, rng=None):
    """Per-session P&L of a minus b on the same sessions: net difference, $/month, 90% bootstrap interval (sessions)."""
    rng = RNG if rng is None else rng
    ss = [d for d in SESS if a <= d <= z]
    pa, pb = collections.defaultdict(float), collections.defaultdict(float)
    for t in Ta:
        pa[t["day"]] += t["pnl"]
    for t in Tb:
        pb[t["day"]] += t["pnl"]
    d = np.array([pa[x] - pb[x] for x in ss])
    bs = d[rng.integers(0, len(d), (NBOOT, len(d)))].sum(axis=1)
    mo = len(ss) / 21
    na = sum(1 for t in Ta if a <= t["day"] <= z)
    return {"sessions": len(ss), "net_diff": round(float(d.sum())), "per_month_diff": round(float(d.sum()) / mo),
            "ci90_net": [round(float(np.percentile(bs, 5))), round(float(np.percentile(bs, 95)))],
            "ci90_per_month": [round(float(np.percentile(bs, 5)) / mo), round(float(np.percentile(bs, 95)) / mo)],
            "per_trade_diff": round(float(d.sum()) / na) if na else None, "sessions_changed": int((np.abs(d) > 0.005).sum())}


def pf_ci(T, a, z):
    p = np.array([t["pnl"] for t in T if a <= t["day"] <= z])
    if len(p) < 5:
        return None
    S = p[RNG.integers(0, len(p), (NBOOT, len(p)))]
    w, l_ = np.where(S > 0, S, 0).sum(1), -np.where(S < 0, S, 0).sum(1)
    pf = np.where(l_ > 0, w / np.maximum(l_, 1e-9), 99.0)
    return {"n": int(len(p)), "pf": round(float(p[p > 0].sum() / -p[p < 0].sum()), 2) if (p < 0).any() else None,
            "ci90": [round(float(np.percentile(pf, 5)), 2), round(float(np.percentile(pf, 95)), 2)],
            "p_pf_below_1": round(float((pf < 1).mean()), 3)}


# A 5-minute feed gap. The live bot (engine/live.py LIT_MAX_LATE_S = 90) does NOT chase a LIT 1m entry seen > 90 s after its
# fill bar opened: a gap that covers the entry moment = a missed trade. GAPS_PER_DAY is the night brief's ops figure
# (UNVERIFIED here); a gap of G minutes hides an entry when the fill bar's first G - 1.5 minutes are inside it.
GAPS_PER_DAY, GAP_MIN, NO_CHASE_MIN = 5, 5.0, 1.5
DAY_MIN = {"spread over the 23-hour Globex day": 1380, "all inside LIT's 02:00-15:30 window": 810}


def gap_cost(res):
    out = {"assumption": f"{GAPS_PER_DAY} gaps a day of {GAP_MIN:g} min (night brief ops figure, not verified here); the bot does "
                         f"not chase an entry seen > {NO_CHASE_MIN * 60:.0f} s late, so a gap over the entry = a missed trade",
           "rows": []}
    for per in ("2026 all", "2026 out-of-sample"):
        o = res["variants"]["L1"][per]
        tpm = o["trades"] / (o["sessions"] / 21)
        exp_ = o["net"] / o["trades"]
        late5 = res["delay_paired"]["L1+5"][per]["per_trade_diff"]
        for lab, dm in DAY_MIN.items():
            ph = GAPS_PER_DAY * (GAP_MIN - NO_CHASE_MIN) / dm
            out["rows"].append({"period": per, "where": lab, "p_entry_hit": round(ph, 4), "trades_month": round(tpm, 1),
                                "missed_trades_month": round(tpm * ph, 2), "exp_per_trade": round(exp_),
                                "cost_month_skip": round(tpm * ph * exp_), "late5_loss_per_trade": late5,
                                "cost_month_if_chased_5min": round(tpm * ph * late5)})
    return out


# ------------------------------------------------------------------------------------------------ slump check (PREREG addendum)
SLUMP_FROM = "2026-10-17"
SLUMP_REFS = [("2026 H1 (tuned)", "2026-01-01", "2026-06-30"), ("2026 Jul 1-Oct 16 (out of sample)", "2026-07-01", "2026-10-16"),
              ("2026 Jul 1-Dec 3 (incl. the stretch)", "2026-07-01", "2026-12-31")]
NDRAW, NMONTH = 100_000, 20_000


def _month_dd(days, n=21):
    """Max drawdown inside a 21-session month and the month's net, from resampled sessions (intraday lows kept)."""
    pn = np.array([d["pnl"] for d in days]); lo = np.array([d["low"] for d in days])
    ix = RNG.integers(0, len(pn), (NMONTH, n))
    P, L = pn[ix], lo[ix]
    eq = P.cumsum(1)
    prev = eq - P
    peak = np.maximum.accumulate(np.concatenate([np.zeros((NMONTH, 1)), eq[:, :-1]], 1), axis=1)
    peak = np.maximum(peak, 0.0)
    dd = np.minimum((prev + L - peak).min(1), 0.0)
    return dd, eq[:, -1]


def slump(T):
    obs = sorted([t for t in T if t["day"] >= SLUMP_FROM], key=lambda t: t["entry_t"])
    n = len(obs)
    o_usd, o_r = sum(t["pnl"] for t in obs), sum(t["r"] for t in obs)
    o_w0, o_w5 = sum(t["pnl"] > 0 for t in obs), sum(t["r"] > 0.5 for t in obs)
    out = {"observed": {"from": SLUMP_FROM, "to": obs[-1]["day"] if obs else None, "trades": n, "net": round(o_usd), "sum_r": round(o_r, 2),
                        "wins_pnl_pos": int(o_w0), "wins_over_half_r": int(o_w5),
                        "trades_list": [{"day": t["day"], "entry_t": int(t["entry_t"]), "dir": t["dir"], "exit": t["exit"], "r": t["r"],
                                         "pnl": t["pnl"], "qty": t["qty"]} for t in obs]},
           "refs": {}}
    for nm, a, z in SLUMP_REFS:
        TT = sorted([t for t in T if a <= t["day"] <= z], key=lambda t: t["entry_t"])
        p = np.array([t["pnl"] for t in TT]); r = np.array([t["r"] for t in TT])
        ix = RNG.integers(0, len(p), (NDRAW, n))
        su, sr = p[ix].sum(1), r[ix].sum(1)
        w0, w5 = (p[ix] > 0).sum(1), (r[ix] > 0.5).sum(1)
        roll_u = np.convolve(p, np.ones(n), "valid"); roll_r = np.convolve(r, np.ones(n), "valid")
        ss = [d for d in SESS if a <= d <= z]
        dd, mnet = _month_dd(rl.days_of(TT, ss))
        lines = {}
        for N in (10, 20, 30):
            jx = RNG.integers(0, len(p), (NDRAW, N))
            ws = (r[jx] > 0.5).sum(1)
            kmax = max([k for k in range(N + 1) if (ws <= k).mean() < 0.05], default=None)
            lines[str(N)] = {"r_p5": round(float(np.percentile(r[jx].sum(1), 5)), 2),
                             "usd_p5": round(float(np.percentile(p[jx].sum(1), 5))),
                             "max_wins_over_half_r_p5": kmax}
        out["refs"][nm] = {
            "trades": int(len(p)), "avg_r": round(float(r.mean()), 3), "exp_usd": round(float(p.mean())),
            "p_usd_le_obs": round(float((su <= o_usd).mean()), 4), "p_r_le_obs": round(float((sr <= o_r).mean()), 4),
            "p_wins_pnl_pos_le_obs": round(float((w0 <= o_w0).mean()), 4), "p_wins_half_r_le_obs": round(float((w5 <= o_w5).mean()), 4),
            "worst_run_usd": round(float(roll_u.min())) if len(roll_u) else None, "worst_run_r": round(float(roll_r.min()), 2) if len(roll_r) else None,
            "runs_as_bad_usd": int((roll_u <= o_usd).sum()), "runs_total": int(len(roll_u)),
            "month_dd_median": round(float(np.median(dd))), "month_dd_p95": round(float(np.percentile(dd, 5))),
            "month_net_median": round(float(np.median(mnet))), "p_month_lose": round(float((mnet < 0).mean()), 3),
            "lines": lines}
    # where the live config stands today on each line (the last N trades of the twin, to the last bar)
    allT = sorted(T, key=lambda t: t["entry_t"])
    ra, rb = out["refs"][SLUMP_REFS[0][0]]["lines"], out["refs"][SLUMP_REFS[1][0]]["lines"]
    out["now"] = {}
    for N in (10, 20, 30):
        L = allT[-N:]
        sr_, su_ = sum(t["r"] for t in L), sum(t["pnl"] for t in L)
        # the two references' 5% lines cross between N (H1 has the wider tail at N = 10), so RED = below BOTH lines (the lower
        # one: probably broken under either picture of the edge), AMBER = below one of them
        lo_r, hi_r = sorted((ra[str(N)]["r_p5"], rb[str(N)]["r_p5"]))
        lo_u, hi_u = sorted((ra[str(N)]["usd_p5"], rb[str(N)]["usd_p5"]))
        st = "RED" if sr_ <= lo_r else "AMBER" if sr_ <= hi_r else "OK"
        # false-alarm check (diagnostic, the line itself is fixed): how often the RED line fires on the backtest before the slump
        pre = np.array([t["r"] for t in allT if SLUMP_REFS[0][1] <= t["day"] < SLUMP_FROM])   # 2026 Jan 1-Oct 16 (1m era)
        below = np.convolve(pre, np.ones(N), "valid") <= lo_r
        out["now"][str(N)] = {"from": L[0]["day"], "sum_r": round(sr_, 2), "net": round(su_), "wins_over_half_r": int(sum(t["r"] > 0.5 for t in L)),
                              "red_r": lo_r, "red_usd": lo_u, "amber_r": hi_r, "amber_usd": hi_u, "status": st,
                              "backtest_windows": int(len(below)), "backtest_windows_red": int(below.sum()),
                              "backtest_red_episodes": int(np.sum(below[1:] & ~below[:-1]) + (1 if len(below) and below[0] else 0))}
    # what the NEXT 10 trades mean (math on the fixed lines, not a new threshold): the stretch stays inside the 20-trade window, so
    # the 20-trade line trips if the next 10 make less than (RED20 - last 10); a second 10-trade block below the 10-trade RED line =
    # two blocks in a row each below a 1-in-20 line (~1 in 400 for a healthy LIT, independence assumed)
    n10, n20 = out["now"]["10"], out["now"]["20"]
    need_r, need_u = round(n20["red_r"] - n10["sum_r"], 2), round(n20["red_usd"] - n10["net"])
    out["next10"] = {"red20_if_next10_below_r": need_r, "red20_if_next10_below_usd": need_u,
                     "broken_if_next10_below_r": n10["red_r"], "broken_if_next10_below_usd": n10["red_usd"], "p_two_blocks": 0.0025,
                     "p_red20_healthy": {}}
    for nm, a, z in SLUMP_REFS[:2]:
        r = np.array([t["r"] for t in T if a <= t["day"] <= z])
        ix = RNG.integers(0, len(r), (NDRAW, 10))
        out["next10"]["p_red20_healthy"][nm] = round(float((r[ix].sum(1) <= need_r).mean()), 3)
    return out


# ------------------------------------------------------------------------------------------------ fleet feed-gap cost (PREREG addendum)
ATLAS_JSON = os.path.join(OUTD, "atlas_delay.json")
WIN_MIN = 810                    # 02:00-15:30 ET: LIT's window, which holds every ATLAS member's entry window
HIDE = {"LIT": 5.0 - 1.5, "ATLAS": 5.0 - 0.75}   # a 5-min gap hides an entry for (5 - the no-chase tolerance) minutes
OUTAGE_P = 120 / (5 * WIN_MIN)   # one 2-hour outage a week inside the window: share of entries it covers
USD_R = {"LIT": (330.0, 800.0), "ATLAS": (760.0, 760.0)}


def fleet_gap(res):
    if not os.path.exists(ATLAS_JSON):
        return None
    A = json.load(open(ATLAS_JSON, encoding="utf-8"))
    L1 = res["variants"]["L1"]
    rows = []
    strat = [("LIT", "LIT (Zlarior + 25K #2)", L1["2026 out-of-sample"], L1["2026 all"])]
    for k, m in A["members"].items():
        d0 = m["delay"]["0"]
        strat.append(("ATLAS", "ATLAS " + m["label"], d0["2026 Jul 1-Dec 3"], d0["2026 all"]))
    tot = [0.0, 0.0]
    for fam, lab, lo_s, hi_s in strat:
        def rm(x):                    # R a month expected from this strategy
            if "per_month_n" in x:
                return x["per_month_n"] * x["avg_r"], x["per_month_n"]
            n_mo = x["trades"] / (x["sessions"] / 21)
            return n_mo * x["avg_r"], n_mo
        (r_lo, n_lo), (r_hi, n_hi) = rm(lo_s), rm(hi_s)
        p_lo = GAPS_PER_DAY * HIDE[fam] / 1380
        p_hi = GAPS_PER_DAY * HIDE[fam] / WIN_MIN + OUTAGE_P
        c_lo, c_hi = r_lo * p_lo * USD_R[fam][0], r_hi * p_hi * USD_R[fam][1]
        tot[0] += c_lo; tot[1] += c_hi
        rows.append({"strategy": lab, "trades_month": [round(n_lo, 1), round(n_hi, 1)], "r_month": [round(r_lo, 2), round(r_hi, 2)],
                     "p_hidden": [round(p_lo, 4), round(p_hi, 4)], "usd_per_r": list(USD_R[fam]),
                     "missed_month": [round(n_lo * p_lo, 2), round(n_hi * p_hi, 2)], "cost_month": [round(c_lo), round(c_hi)]})
    return {"rows": rows, "total_month": [round(tot[0]), round(tot[1])],
            "low_case": f"{GAPS_PER_DAY} five-minute gaps a day spread over the 23-hour day; Jul 1-Dec 3 expectancy; LIT $330 / R",
            "high_case": f"the same gaps all inside 02:00-15:30 ET plus one 2-hour outage a week there; full-2026 expectancy; LIT $800 / R",
            "atlas_delay": {k: {"label": m["label"], **{f"late{d}": {s: m["delay"][d][s] for s in ("2021-25", "2026 H1", "2026 Jul 1-Dec 3", "2026 all")}
                                                         for d in ("0", "1", "2")}} for k, m in A["members"].items()}}


# ------------------------------------------------------------------------------------------------ measured feed gaps (round 3)
# Every in-session (02:00-15:30 ET, weekdays) feed or bot event the repo documents for Oct 19 - Dec 9 2026. The PC's own logs are
# not in the repo; these are the cloud's records of them (each with its file). min = window minutes lost when the doc gives them.
OBS_FROM, OBS_TO = "2026-10-19", "2026-12-09"
FEED_EVENTS = [
    {"day": "2026-11-03", "kind": "not armed", "min": None, "src": "research/missed-audit-2026-12-01/RESULT.md",
     "what": "bot re-set up by hand 20:51 ET, after the 15:39 LIT signal (missed, a +0.21R winner)"},
    {"day": "2026-11-10", "kind": "bot off", "min": 810, "src": "research/missed-audit-2026-12-01/RESULT.md",
     "what": "PC bot off Mon Nov 9 15:55 -> Sun Nov 15 20:39 ET: 4 sessions, 7 twin signals missed (all losers: +$1,307 dodged)"},
    {"day": "2026-11-11", "kind": "bot off", "min": 810, "src": "research/missed-audit-2026-12-01/RESULT.md", "what": "same outage"},
    {"day": "2026-11-12", "kind": "bot off", "min": 810, "src": "research/missed-audit-2026-12-01/RESULT.md", "what": "same outage"},
    {"day": "2026-11-13", "kind": "bot off", "min": 810, "src": "research/missed-audit-2026-12-01/RESULT.md", "what": "same outage"},
    {"day": "2026-11-26", "kind": "feed blip", "min": 15, "src": "docs/ERROR_SWEEP_2026-11-26.md",
     "what": "FEED STALE 10:15 ET, gone by 10:30 (one late LE_BarFeed 1m bar; no setup pending)"},
    {"day": "2026-11-27", "kind": "disarmed", "min": None, "src": "research/missed-audit-2026-12-01/RESULT.md",
     "what": "torn NinjaTrader state file -> STARTUP DISARMED: the 10:10 S/R winner missed on 2 accounts (-$605)"},
    {"day": "2026-12-08", "kind": "feed blip", "min": None, "src": "research/findings/LEDGER.md (12-08 18:31 round)", "what": "FEED STALE 05:15 ET"},
    {"day": "2026-12-08", "kind": "feed blip", "min": None, "src": "research/findings/LEDGER.md (12-08 18:31 round)", "what": "FEED STALE 07:15 ET"},
    {"day": "2026-12-08", "kind": "frozen", "min": 474, "src": "STATE.md (2026-12-08 16:40 ET line)",
     "what": "server froze ~07:36 ET, kept its port, back 16:40 ET: 07:36-15:30 of the window lost"},
    {"day": "2026-12-09", "kind": "feed blip", "min": 15, "src": "research/findings/LEDGER.md (12-09 09:40 round)", "what": "FEED STALE 03:21 ET, cleared within 15 min"},
    {"day": "2026-12-09", "kind": "feed blip", "min": 15, "src": "research/findings/LEDGER.md (12-09 09:40 round)", "what": "FEED STALE 04:31 ET, cleared within 15 min"},
    {"day": "2026-12-09", "kind": "feed blip", "min": 15, "src": "research/findings/LEDGER.md (12-09 09:40 round)", "what": "FEED STALE 08:33 ET, cleared within 15 min"},
    {"day": "2026-12-09", "kind": "feed blip", "min": 8, "src": "research/findings/LEDGER.md (12-09 12:35 round)", "what": "FEED STALE 11:37 ET, cleared by 11:45"},
]
BLIP_BLIND = (10, 22)            # minutes blind per blip: 7 min until FEED STALE + 3-15 min until it clears
LATENCY = {"median_s": 4, "range_s": [3, 5], "slip_usd_month": 25, "src": "research/fastentry-2026-12-02/RESULT.md (PC audit Oct 19-Dec 2)"}


def _sessions_obs():
    import pandas as pd
    days = pd.bdate_range(OBS_FROM, OBS_TO).strftime("%Y-%m-%d")
    return list(days)                 # Thanksgiving (Nov 26) traded to 13:00, so every weekday counts


def archive_gaps():
    """Missing 1m bars inside 02:00-15:30 ET in the PC-era archive (data/NQ_1m.csv after the TradingView export, Oct 19 - Dec 3)."""
    import pandas as pd
    t = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"), usecols=["time"])["time"].to_numpy()
    loc = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
    df = pd.DataFrame({"day": loc.strftime("%Y-%m-%d"), "mod": loc.hour * 60 + loc.minute, "wd": loc.weekday})
    w = df[(df["mod"] >= 120) & (df["mod"] < 930) & (df["wd"] < 5) & (df["day"] >= OBS_FROM) & (df["day"] <= "2026-12-03")]
    runs = []
    for day, g in w.groupby("day"):
        miss = sorted(set(range(120, 930)) - set(int(x) for x in g["mod"]))
        start = prev = None
        for m in miss + [None]:
            if m is not None and prev is not None and m == prev + 1:
                prev = m
                continue
            if start is not None:
                runs.append([day, f"{start // 60:02d}:{start % 60:02d}", prev - start + 1])
            start = prev = m
    early = {"2026-11-26": "Thanksgiving halt 13:00", "2026-11-27": "early close 13:15"}
    return {"sessions": int(w["day"].nunique()), "gaps": [r + [early.get(r[0], "")] for r in runs],
            "gaps_not_market_closed": sum(1 for r in runs if r[0] not in early)}


def feed_evidence(res):
    fg = res.get("fleet_gap")
    if not fg:
        return None
    exp_lo = sum(r["r_month"][0] * r["usd_per_r"][0] for r in fg["rows"])     # fleet backtest $ a month, low / high case
    exp_hi = sum(r["r_month"][1] * r["usd_per_r"][1] for r in fg["rows"])
    S = _sessions_obs()
    n = len(S)
    blips = [e for e in FEED_EVENTS if e["kind"] == "feed blip"]
    early = [e for e in blips if e["day"] < "2026-12-08"]
    recent = [e for e in blips if e["day"] >= "2026-12-08"]
    n_recent = sum(1 for d in S if d >= "2026-12-08")
    rate_lo, rate_hi = len(early) / (n - n_recent), len(recent) / n_recent
    p_lo, p_hi = rate_lo * BLIP_BLIND[0] / WIN_MIN, rate_hi * BLIP_BLIND[1] / WIN_MIN
    down = sum(e["min"] for e in FEED_EVENTS if e["kind"] in ("bot off", "frozen"))
    unk = [e for e in FEED_EVENTS if e["kind"] in ("not armed", "disarmed")]
    sh_lo, sh_hi = down / (n * WIN_MIN), (down + WIN_MIN * len(unk)) / (n * WIN_MIN)
    blip_cost = [round(p_lo * exp_lo), round(p_hi * exp_hi)]
    out_cost = [round(sh_lo * exp_lo), round(sh_hi * exp_hi)]
    return {"window": f"{OBS_FROM} .. {OBS_TO}, {n} sessions, 02:00-15:30 ET", "events": FEED_EVENTS,
            "fleet_expectancy_month": [round(exp_lo), round(exp_hi)],
            "blips": {"early_rate_day": round(rate_lo, 3), "early_sessions": n - n_recent, "early_n": len(early),
                      "recent_rate_day": round(rate_hi, 2), "recent_sessions": n_recent, "recent_n": len(recent),
                      "blind_min_each": list(BLIP_BLIND), "p_blind": [round(p_lo, 5), round(p_hi, 4)], "cost_month": blip_cost},
            "outages": {"window_min_down": down, "unknown_length_events": len(unk), "share": [round(sh_lo, 4), round(sh_hi, 4)],
                        "cost_month": out_cost,
                        "realized_nov": {"missed": 11, "left_on_table": -659, "dodged_losers": 1447,
                                         "src": "research/missed-audit-2026-12-01/RESULT.md (Nov 1 - Dec 1)"}},
            "latency": LATENCY, "archive": archive_gaps(),
            "pc_exec_audit": {"from": "2026-10-19", "to": "2026-12-02", "missed": 3, "missed_pc_on": 1, "missed_backtest_usd": -579.9,
                              "src": "research/fastentry-2026-12-02/recent_fills.json pc_exec_audit (missed trades' backtest P&L: losers)"},
            "total_month": [blip_cost[0] + out_cost[0] + LATENCY["slip_usd_month"], blip_cost[1] + out_cost[1] + LATENCY["slip_usd_month"]],
            # central: every documented blip averaged over all 38 sessions at the middle blind time, the known down minutes, the
            # middle fleet expectancy
            "central": {"blips": round(len(blips) / n * sum(BLIP_BLIND) / 2 / WIN_MIN * (exp_lo + exp_hi) / 2),
                        "outages": round(sh_lo * (exp_lo + exp_hi) / 2), "latency": LATENCY["slip_usd_month"]}}


# ------------------------------------------------------------------------------------------------ main
def short(o):
    keys = ("trades", "tpw", "pf", "net", "per_month", "max_dd", "avg_r", "win_pct", "eval_p10", "eval_f10", "tf1m_pct")
    return {k: o.get(k) for k in keys}


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "data": {"nq_5m_first_day": str(M.days[0][0]), "nq_5m_last_day": str(M.days[-1][0]), "sessions": len(SESS),
                    "first_session": SESS[0], "last_session": SESS[-1], "data_key": rl._data_key()},
           "params_live": {k: P_L1[k] for k in LIVE}, "variants": {}, "delay": {}}
    B1 = F.bars(M, "1m")
    full = sorted(str(M.days[k][0]) for k in B1.full)
    res["data"]["full_1m_days"] = len(full)
    res["data"]["full_1m_first"], res["data"]["full_1m_last"] = full[0], full[-1]
    res["data"]["sessions_2026_not_full_1m"] = [d for d in SESS if d >= "2026-01-01" and d not in set(full)]
    runs = {}
    for nm, P in (("L1", P_L1), ("L5", P_L5), ("L1n", P_L1N)):
        T, sig = run(P)
        runs[nm] = (T, sig)
        res["variants"][nm] = table(T, sig)
        print(nm, {k: short(v) for k, v in res["variants"][nm].items() if k in ("2021-25", "2026 all")}, flush=True)
    # reproduction check: L1 at $1.40 on the published sessions == run lit_live
    T1 = runs["L1"][0]
    ref = rl.load("lit_live")
    c = ref["trade_cols"]
    kr = sorted((r[c.index("day")], r[c.index("entry_t")], r[c.index("exit")]) for r in ref["trades"])
    km = sorted((t["day"], t["entry_t"], t["exit"]) for t in T1 if t["day"] <= "2026-10-16")
    res["repro_lit_live"] = {"stored_trades": len(kr), "ours": len(km), "identical": kr == km}
    print("repro lit_live:", res["repro_lit_live"], flush=True)
    # matched days 2026
    res["matched_2026"], rows = matched(runs["L1"][0], runs["L5"][0], runs["L1"][1], runs["L5"][1])
    with open(os.path.join(OUT, "matched_2026.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # entry delay
    dl = {}
    for base, P, ns in (("L5", P_L5, (0, 1, 2, 3)), ("L1", P_L1, (0, 1, 2, 3, 5, 10))):
        for n in ns:
            T, sig = runs[base] if n == 0 else run({**P, "entry_delay": n})
            dl[(base, n)] = T
            res["delay"][f"{base}+{n}"] = {k: short(v) for k, v in table(T, sig).items()}
            print("delay", base, n, short(res["delay"][f"{base}+{n}"]["2026 all"]), flush=True)
    # uncertainty: paired per-session differences (bootstrap over sessions) and PF intervals (bootstrap over trades)
    SP = dict((nm, (a, z)) for nm, a, z in PERIODS + ROLLUPS)
    res["paired"] = {"resolution_L1_minus_L5": {p_: paired(runs["L1"][0], runs["L5"][0], *SP[p_])
                                                for p_ in ("2026 all", "2026 H1 (tuned)", "2026 out-of-sample")},
                     "t_check_L1_minus_L1n": {p_: paired(runs["L1"][0], runs["L1n"][0], *SP[p_])
                                              for p_ in ("2026 all", "2026 out-of-sample")}}
    # 2021-25 (DATA_REQUEST.md section 5 verdict input; ~0 until 1m history exists): its own generator, so adding it moved no
    # other bootstrap number
    res["paired"]["resolution_L1_minus_L5"]["2021-25"] = paired(runs["L1"][0], runs["L5"][0], *SP["2021-25"],
                                                                rng=np.random.default_rng(20261211))
    res["delay_paired"] = {}
    for (base, n), T in dl.items():
        if n == 0:
            continue
        pers = ("2026 all", "2026 H1 (tuned)", "2026 out-of-sample") + (("2021-25",) if base == "L5" else ())
        res["delay_paired"][f"{base}+{n}"] = {p_: paired(dl[(base, 0)], T, *SP[p_]) for p_ in pers}
    res["pf_ci"] = {f"{v} {p_}": pf_ci(runs[v][0], *SP[p_]) for v in ("L1", "L5")
                    for p_ in ("2021-25", "2026 all", "2026 H1 (tuned)", "2026 out-of-sample", "2022", "2023", "2024", "2025")
                    if not (v == "L1" and p_ in ("2022", "2023", "2024"))}
    res["gap_cost"] = gap_cost(res)
    res["slump"] = slump(runs["L1"][0])
    res["fleet_gap"] = fleet_gap(res)
    res["feed_evidence"] = feed_evidence(res)
    json.dump(res, open(os.path.join(OUT, "results.json"), "w", encoding="utf-8"), indent=1, default=str)
    # csv tables
    cols = ["variant", "period", "sessions", "signals", "trades", "fill_pct", "tpw", "tf1m_pct", "entry_min_med", "stop_pts_med",
            "tgt_pts_med", "tgt_r_med", "avg_r", "mfe_r", "mae_r", "win_pct", "pf", "net", "per_month", "max_dd", "exp_trade",
            "cost_trade", "cost_r", "qty_med", "eval_p10", "eval_f10", "eval_pass_med"]
    with open(os.path.join(OUT, "periods.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for v, tab in res["variants"].items():
            for p, o in tab.items():
                w.writerow([v, p] + [o.get(k) for k in cols[2:]])
    with open(os.path.join(OUT, "delay.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        # bars_late counts executor bars: 1m on 1m days (2026), 5m elsewhere (L1 before 2026 = L5: there are no 1m bars)
        w.writerow(["variant", "bars_late", "minutes_late", "executor", "period", "trades", "tpw", "pf", "net", "per_month", "max_dd",
                    "avg_r", "win_pct"])
        for key, tab in res["delay"].items():
            v, n = key.split("+")
            for p, o in tab.items():
                ex = "1m" if (o.get("tf1m_pct") or 0) > 50 else "5m"
                w.writerow([v, n, int(n) * (1 if ex == "1m" else 5), ex, p] +
                           [o.get(k) for k in ("trades", "tpw", "pf", "net", "per_month", "max_dd", "avg_r", "win_pct")])
    if LTF_ADD:
        print("wrote", OUT, "(validation run: web json untouched)", flush=True)
        return
    web(res, _ledger())
    print("wrote", OUT, "and", WEB, flush=True)


def _ledger():
    """The LIT-only live ledger + lines.json (tools/aegis_lit_ledger.py reads results.json, written above)."""
    try:
        from tools import aegis_lit_ledger as LL
        return LL.main()
    except Exception as e:  # noqa: BLE001 - the site json still builds without the ledger
        print("ledger skipped:", repr(e), flush=True)
        return None


def _m(v):
    return ("-$" if v < 0 else "+$") + f"{abs(int(round(v))):,}"


def _pc(x):
    return f"{100 * x:.0f}%" if x >= 0.095 else f"{100 * x:.1f}%"


def _why(m26):
    w = m26.get("only_1m_why_5m_missed") or {}
    lab = {"no CISD close in the window": "no 5m close past the CISD level in 20 min",
           "confirmed, but the fill left < 1.5R to the target (or no size)": "the later 5m fill left < 1.5R to the target",
           "sweep extreme broke before a confirmation": "the stop level broke before the 5m confirmation"}
    return "; ".join(f"{v['n']} {lab.get(k, k)}: {_m(v['pnl_1m'])}" for k, v in w.items())


def web(res, led=None):
    """tools/web_public/aegis/data/litbase.json (AEGIS site contract v1). Every number comes from res (+ the ledger build)."""
    V = res["variants"]
    L1, L5 = V["L1"], V["L5"]
    a, b, c = L1["2026 all"], L5["2026 all"], L5["2021-25"]
    o1, o5 = L1["2026 out-of-sample"], L5["2026 out-of-sample"]
    h1 = L1["2026 H1 (tuned)"]
    nw1, nw5 = L1["2026 Oct 17-Dec 3 (new)"], L5["2026 Oct 17-Dec 3 (new)"]
    rz = res["paired"]["resolution_L1_minus_L5"]
    gap = a["per_month"] - c["per_month"]
    res_mo, reg_mo = a["per_month"] - b["per_month"], b["per_month"] - c["per_month"]
    sh_res = round(100 * res_mo / gap) if gap else None
    dp = res["delay_paired"]
    gc = res["gap_cost"]["rows"]
    gmin, gmax = min(r["cost_month_skip"] for r in gc), max(r["cost_month_skip"] for r in gc)
    ci = res["pf_ci"]
    sl = res["slump"]
    slA, slB = sl["refs"][SLUMP_REFS[0][0]], sl["refs"][SLUMP_REFS[1][0]]
    sn = sl["now"]
    nx = sl["next10"]
    fg = res.get("fleet_gap")
    fe = res.get("feed_evidence")
    sig = (led or {}).get("signals") or []
    lrows = (led or {}).get("rows") or []
    mistag = [r for r in lrows if r["strategy"].startswith("ATLAS") and r["source_tag"].upper().startswith("LIT")]
    on_lit = [r for r in lrows if r["strategy"].startswith("ATLAS") and r["account"] in ("Zlarior 50K", "Zlarior 25K #2")]
    AD = {"EMA": {"short": "EMA"}, "MD": {"short": "MACD"}, "SR": {"short": "S/R"}}
    if fg:
        at0 = sum(fg["atlas_delay"][k]["late0"]["2026 all"]["usd_month_500"] for k in AD)
        at1 = sum(fg["atlas_delay"][k]["late1"]["2026 all"].get("chg_usd_month_500", 0) for k in AD)
    cards = [
        {"label": "Live LIT, 1m entries, 2026", "value": f"{_m(a['net'])} · PF {a['pf']}",
         "note": f"{a['trades']} trades, {a['tpw']}/wk, {_m(a['per_month'])}/mo, max DD {_m(a['max_dd'])} ($1.90/micro + 1 tick)", "level": "ok"},
        {"label": "Same LIT on 5m bars only, 2026", "value": f"{_m(b['net'])} · PF {b['pf']}",
         "note": f"{b['trades']} trades, {b['tpw']}/wk (below the 2-4 rule), {_m(b['per_month'])}/mo", "level": "warn"},
        {"label": "Same 5m LIT, 2021-25 (5 years)", "value": f"{_m(c['net'])} · PF {c['pf']}",
         "note": f"{c['trades']} trades, max DD {_m(c['max_dd'])}; 2023 alone {_m(L5['2023']['net'])}", "level": "bad"},
        {"label": "Why 2026 looks better than history", "value": f"{sh_res}% data / {100 - sh_res}% market",
         "note": f"1m entries add {_m(res_mo)}/mo (90% range {_m(rz['2026 all']['ci90_per_month'][0])} to "
                 f"{_m(rz['2026 all']['ci90_per_month'][1])}); 2026 vs 2021-25 on 5m adds {_m(reg_mo)}/mo, inside the noise", "level": "info"},
        {"label": "2026 after the tuning (Jul 1-Dec 3)", "value": f"{_m(o1['net'])} · PF {o1['pf']}",
         "note": f"{o1['trades']} trades, {_m(o1['per_month'])}/mo = {round(100 * o1['per_month'] / h1['per_month'])}% of the tuned half's "
                 f"{_m(h1['per_month'])}/mo", "level": "warn"},
        {"label": "Recent slump (Oct 17-Dec 3)", "value": f"{_m(nw1['net'])} · {nw1['trades']} trades, {sl['observed']['wins_over_half_r']} real winners",
         "note": f"a run this bad: {_pc(slA['p_usd_le_obs'])} chance (Jan-Jun picture), {_pc(slB['p_usd_le_obs'])} (Jul-Oct); Jan-Jun itself "
                 f"had a 10-trade run of {_m(slA['worst_run_usd'])} and recovered", "level": "warn"},
        {"label": "'LIT is probably broken' line", "value": f"next 10 trades < {nx['broken_if_next10_below_r']}R (about {_m(nx['broken_if_next10_below_usd'])})",
         "note": f"= a 2nd 10-trade block in a row below the 1-in-20 line (about 1 in 400 for a healthy LIT). Watch line: last 20 < "
                 f"{sn['20']['red_r']}R (about {_m(sn['20']['red_usd'])}), now {sn['20']['sum_r']:+}R; it trips if the next 10 make < "
                 f"+{nx['red20_if_next10_below_r']}R, which a healthy LIT does {_pc(min(nx['p_red20_healthy'].values()))}-"
                 f"{_pc(max(nx['p_red20_healthy'].values()))} of the time",
         "level": "bad" if sn["20"]["status"] == "RED" else "warn" if any(v["status"] != "OK" for v in sn.values()) else "ok"},
        {"label": "Worst month drawdown to expect (LIT)", "value": f"{_m(slB['month_dd_median'])} typical",
         "note": f"{_m(min(slA['month_dd_p95'], slB['month_dd_p95']))} in a bad month (1 in 20); a losing month about 1 in "
                 f"{round(1 / max(slB['p_month_lose'], 1e-9))} (LIT size rule)", "level": "info"},
        {"label": "Entry 2 minutes late (1m)", "value": f"{_m(-dp['L1+2']['2026 all']['per_month_diff'])}/mo",
         "note": f"if every 2026 entry were 2 min late; 1 min late {_m(-dp['L1+1']['2026 all']['per_month_diff'])}/mo (not clear), "
                 f"5 min late {_m(-dp['L1+5']['2026 all']['per_month_diff'])}/mo", "level": "warn"},
        {"label": "One 5-minute feed gap", "value": f"${gmin}-${gmax} a month",
         "note": "the bot skips an entry seen >90 s late, so a gap over the entry = one missed trade "
                 f"(${o1['exp_trade']}-${a['exp_trade']} average); 5 gaps a day assumed (ops figure)", "level": "info"},
    ]
    if fg:
        cards += [
            {"label": "ATLAS entry 1 bar (5 min) late", "value": f"{_m(at1)}/mo",
             "note": f"of {_m(at0)}/mo on time (2026, $500 a trade, one account): " + ", ".join(
                 f"{AD[k]['short']} {_m(fg['atlas_delay'][k]['late1']['2026 all'].get('chg_usd_month_500', 0))}" for k in AD), "level": "warn"},
            ]
    if fe:
        ce = fe["central"]
        cards += [
            {"label": "What gaps and outages cost the fleet (measured)", "value": f"~${sum(ce.values()):,} a month",
             "note": f"range ${fe['total_month'][0]:,}-${fe['total_month'][1]:,} (backtest money). Bot down / frozen in session "
                     f"{_pc(fe['outages']['share'][0])}-{_pc(fe['outages']['share'][1])} of the time Oct 19-Dec 9 = ~${ce['outages']:,}; "
                     f"short FEED STALE blips ~${ce['blips']:,}; 4 s latency ~${ce['latency']}. The 5-gaps-a-day model said "
                     f"${fg['total_month'][0]:,}-${fg['total_month'][1]:,}", "level": "warn"}]
    if sig:
        cards += [
            {"label": "LIT live ledger (real fills, Oct 28 - Dec 3)", "value": f"{len(sig)} LIT trades, {sum(s_['r'] for s_ in sig if s_['r'] is not None):+.2f}R",
             "note": f"{_m(sum(s_['usd'] for s_ in sig))} over the accounts that took them; each one = its backtest twin (all stops). "
                     f"{len(on_lit)} ATLAS combo trades sat on the Zlarior accounts ({len(mistag)} tagged LIT by the trades export); "
                     f"lines.json runs the lines on the {len(sig)} (pending: {len(sig)} of 10)",
             "level": "info"}]
    yr = []
    for nm in ("2021 (Nov-Dec)", "2022", "2023", "2024", "2025", "2026 H1 (tuned)", "2026 Jul-Oct 16 (check)",
               "2026 Oct 17-Dec 3 (new)", "2021-25", "2026 all"):
        x, y = L5[nm], L1[nm]
        one = nm.startswith("2026")
        yr.append([nm, x["trades"], x["tpw"], x["pf"], _m(x["net"]), _m(x["per_month"]), _m(x["max_dd"]),
                   y["pf"] if one else "no 1m data", _m(y["net"]) if one else "-", _m(y["per_month"]) if one else "-"])
    side = []
    rows_ = [("Signals (limit placed)", "signals"), ("Trades", "trades"), ("Signals that became trades %", "fill_pct"),
             ("Trades / week", "tpw"), ("Minutes from signal to fill (median)", "entry_min_med"), ("Stop, points (median)", "stop_pts_med"),
             ("Target, points (median)", "tgt_pts_med"), ("Target in R (median)", "tgt_r_med"), ("Average R", "avg_r"),
             ("Best move MFE, R (avg)", "mfe_r"), ("Worst move MAE, R (avg)", "mae_r"), ("Win %", "win_pct"),
             ("Costs $ / trade", "cost_trade"), ("PF", "pf"), ("Net $", "net"), ("$ / month", "per_month"), ("Max drawdown $", "max_dd"),
             ("50K eval passed in 2 wk % (LIT size rule)", "eval_p10"), ("50K eval failed in 2 wk % (LIT size rule)", "eval_f10")]
    for lab, k in rows_:
        f = (lambda v: _m(v)) if k in ("net", "per_month", "max_dd") else (lambda v: v)
        side.append([lab, f(a[k]), f(b[k]), f(o1[k]), f(o5[k]), f(c[k])])
    dl = []
    for key, lab in (("L1+1", "1m entry, 1 min late"), ("L1+2", "1m entry, 2 min late"), ("L1+3", "1m entry, 3 min late"),
                     ("L1+5", "1m entry, 5 min late"), ("L1+10", "1m entry, 10 min late"), ("L5+1", "5m entry, 1 bar (5 min) late"),
                     ("L5+2", "5m entry, 2 bars late"), ("L5+3", "5m entry, 3 bars late")):
        q = dp[key]
        dl.append([lab, _m(-q["2026 all"]["per_month_diff"]), _m(-q["2026 all"]["per_trade_diff"]),
                   _m(-q["2026 H1 (tuned)"]["per_month_diff"]), _m(-q["2026 out-of-sample"]["per_month_diff"]),
                   _m(-q["2021-25"]["per_month_diff"]) if "2021-25" in q else "no 1m data"])
    att = [["1m vs 5m entries, same 2026 days (data resolution)", _m(res_mo), f"{sh_res}%",
            f"{_m(rz['2026 all']['ci90_per_month'][0])} to {_m(rz['2026 all']['ci90_per_month'][1])}"],
           ["2026 vs 2021-25, both 5m (market / sample)", _m(reg_mo), f"{100 - sh_res}%",
            f"PF {ci['L5 2026 all']['ci90'][0]}-{ci['L5 2026 all']['ci90'][1]} vs {ci['L5 2021-25']['ci90'][0]}-{ci['L5 2021-25']['ci90'][1]} (overlap)"],
           ["  of which the 15-minute check (1m only)", _m(res["paired"]["t_check_L1_minus_L1n"]["2026 all"]["per_month_diff"]), "-",
            f"{_m(res['paired']['t_check_L1_minus_L1n']['2026 all']['ci90_per_month'][0])} to "
            f"{_m(res['paired']['t_check_L1_minus_L1n']['2026 all']['ci90_per_month'][1])}"],
           ["1m effect, tuned half only (Jan-Jun)", _m(rz["2026 H1 (tuned)"]["per_month_diff"]), "-",
            f"{_m(rz['2026 H1 (tuned)']['ci90_per_month'][0])} to {_m(rz['2026 H1 (tuned)']['ci90_per_month'][1])}"],
           ["1m effect, after tuning (Jul 1-Dec 3)", _m(rz["2026 out-of-sample"]["per_month_diff"]), "-",
            f"{_m(rz['2026 out-of-sample']['ci90_per_month'][0])} to {_m(rz['2026 out-of-sample']['ci90_per_month'][1])}"]]
    m26 = res["matched_2026"]
    findings = [
        {"kind": "evidence", "text": f"Run the same LIT rules on 5m bars only and 2026 drops from {_m(a['net'])} (PF {a['pf']}) to "
                                     f"{_m(b['net'])} (PF {b['pf']}); 2021-25 on 5m is {_m(c['net'])} (PF {c['pf']}). Most of the 2026 edge "
                                     "comes from entering on 1-minute candles, which only exist for 2026."},
        {"kind": "evidence", "text": f"The 1m entry turns {a['fill_pct']}% of setups into trades vs {b['fill_pct']}% on 5m (2021-25 on 5m: "
                                     f"{c['fill_pct']}%). On {m26['only_1m_days']} days of 2026 only the 1m entry traded: "
                                     f"{_m(m26['pnl_only_1m'])} ({_why(m26)}). On {m26['same_setup_days']} same-setup days it filled a median "
                                     f"{m26['entry_better_pts_med']} pts better and {m26['entry_later_min_med']} min sooner: "
                                     f"{_m(m26['pnl_same_setup_1m'])} vs {_m(m26['pnl_same_setup_5m'])}."},
        {"kind": "math", "text": f"Gap 2026 vs 2021-25 = {_m(gap)}/mo: {_m(res_mo)} data resolution ({sh_res}%) + {_m(reg_mo)} market "
                                 f"({100 - sh_res}%). Costs are ${a['cost_trade']}-${c['cost_trade']} a trade (3-5% of the risk): not the reason."},
        {"kind": "evidence", "text": f"At 5m, 2026 (PF {b['pf']}) looks like a good normal year, not a new market: 2022 was PF "
                                     f"{L5['2022']['pf']}, 2023 {L5['2023']['pf']}, 2024 {L5['2024']['pf']}, 2025 {L5['2025']['pf']}."},
        {"kind": "evidence", "text": f"The 1m edge shrinks after the tuning half: {_m(rz['2026 H1 (tuned)']['per_month_diff'])}/mo in Jan-Jun, "
                                     f"{_m(rz['2026 out-of-sample']['per_month_diff'])}/mo Jul 1-Dec 3 (still above zero: 90% range "
                                     f"{_m(rz['2026 out-of-sample']['ci90_per_month'][0])} to {_m(rz['2026 out-of-sample']['ci90_per_month'][1])})."},
        {"kind": "evidence", "text": f"Late entries hurt 2026 but not 2021-25: one 5m bar late changes 2026 by "
                                     f"{_m(-dp['L5+1']['2026 all']['per_month_diff'])}/mo and 2021-25 by {_m(-dp['L5+1']['2021-25']['per_month_diff'])}/mo "
                                     f"(late was no worse there). On 1m, 2 min late changes 2026 by {_m(-dp['L1+2']['2026 all']['per_month_diff'])}/mo, "
                                     f"but after the tuning half the effect is noisy (1 min late {_m(-dp['L1+1']['2026 out-of-sample']['per_month_diff'])}/mo, "
                                     f"5 min late {_m(-dp['L1+5']['2026 out-of-sample']['per_month_diff'])}/mo)."},
        {"kind": "unverified", "text": "Feed-gap cost uses the ops figure of ~5 five-minute FEED STALE gaps a day (not measured here). Because the "
                                       f"bot does not chase an entry more than 90 s late, a gap over the entry is a missed trade: about "
                                       f"${gmin}-${gmax} a month on average. A bot that is always 1-2 min slow would cost far more."},
        {"kind": "hypothesis", "text": "The 1m entry may be a real improvement (it reacts to the sweep sooner with a tighter stop) or a 2026 fit. "
                                       "Only 1m NQ history for 2021-25 (NinjaTrader download) can tell; until then LIT stays unvalidated."},
    ]
    findings += [
        {"kind": "evidence", "text": f"The Oct 17-Dec 3 stretch (10 trades, {_m(sl['observed']['net'])}, {sl['observed']['sum_r']}R, no trade above "
                                     f"+0.5R) has about a {_pc(max(slA['p_usd_le_obs'], slB['p_usd_le_obs']))} chance under the 2026 backtest "
                                     f"({_pc(min(slA['p_r_le_obs'], slB['p_r_le_obs']))}-{_pc(max(slA['p_r_le_obs'], slB['p_r_le_obs']))} by R): unusual. But the last 20 trades are still "
                                     f"{sn['20']['sum_r']:+}R ({_m(sn['20']['net'])}), and Jan-Jun had a 10-trade run of {_m(slA['worst_run_usd'])}."},
        {"kind": "math", "text": "Each line is a 1-in-20 line for one look. Checked after every trade it fires more often: on the Jan 1-Oct 16 "
                                 f"backtest (+${res['variants']['L1']['2026 H1 (tuned)']['net'] + res['variants']['L1']['2026 Jul-Oct 16 (check)']['net']:,}) the 10-trade line fired {sn['10']['backtest_red_episodes']} times, the 20-trade line "
                                 f"{sn['20']['backtest_red_episodes']} times, the 30-trade line {sn['30']['backtest_red_episodes']} times. So: 10-trade RED = look "
                                 "closer (today). Because today's bad block stays inside the 20-trade window, the 20-trade line trips if the next 10 trades make "
                                 f"less than +{nx['red20_if_next10_below_r']}R, which a healthy LIT does {_pc(min(nx['p_red20_healthy'].values()))}-"
                                 f"{_pc(max(nx['p_red20_healthy'].values()))} of the time: a watch line now, not proof. The probably-broken line: "
                                 f"the next 10 trades also below {nx['broken_if_next10_below_r']}R (about {_m(nx['broken_if_next10_below_usd'])}). "
                                 "RED is the lower of the two references' lines (the addendum named them by reference, but they cross)."},
        {"kind": "evidence", "text": "Correction to round 2: the Nov 30 02:10, Dec 1 03:00 and Dec 2 02:30 fills on the 50K and the 25K #2 are not "
                                     "LIT trades that differ from the twin. Dec 1 03:00 is the ATLAS EMA and Dec 2 02:30 the ATLAS MACD entry (same "
                                     "minute, side and price as each member's twin; the trades export tags every trade on those accounts LIT). "
                                     "Nov 30 02:10 is UNCERTAIN: the missed audit's LIT twin and the ATLAS MACD twin both entered short then. "
                                     "Every certain live LIT trade (Oct 28, Nov 16, Dec 1 09:04 on the Rapid, Dec 3) matched its twin: all stops."},
    ]
    if fg:
        findings += [
            {"kind": "evidence", "text": f"ATLAS one 5m bar late loses ${-at1:,.0f}/mo of {_m(at0)}/mo (2026, $500 a trade): EMA and S/R lose most of "
                                         "their edge, MACD little. Two bars late loses more. On 2021-25 the members are close to break-even anyway."},
        ]
    if fe:
        b_, o_ = fe["blips"], fe["outages"]
        findings += [
            {"kind": "evidence", "text": f"Measured, {fe['window']}: the bot was down or frozen in session {o_['window_min_down']:,} window minutes "
                                         f"(Nov 10-13 off, Dec 8 frozen 07:36-15:30) plus {o_['unknown_length_events']} events of unknown length "
                                         f"(Nov 3 not armed, Nov 27 disarmed) = {_pc(o_['share'][0])}-{_pc(o_['share'][1])} of session time. "
                                         f"Short FEED STALE blips: {b_['early_n']} in the {b_['early_sessions']} sessions to Dec 7, then {b_['recent_n']} "
                                         f"on Dec 8-9. Bar latency: median {fe['latency']['median_s']} s. The PC's saved bar archive has no hole "
                                         f"in {fe['archive']['sessions']} sessions (NinjaTrader reloads history), so it cannot show live gaps."},
            {"kind": "math", "text": f"Cost in backtest money (fleet expectancy ${fe['fleet_expectancy_month'][0]:,}-${fe['fleet_expectancy_month'][1]:,}/mo): "
                                     f"outages ${o_['cost_month'][0]:,}-${o_['cost_month'][1]:,}/mo, blips ${b_['cost_month'][0]:,}-${b_['cost_month'][1]:,}/mo "
                                     f"(about ${fe['central']['blips']} on the 38-session average; the high end only if Dec 8-9's 3 a day continues), "
                                     f"latency slip ~${fe['latency']['slip_usd_month']}. Central ~${sum(fe['central'].values()):,}/mo, almost all outages: "
                                     "ARGUS pays when it shortens a down or frozen bot, not by catching 5-minute gaps."},
            {"kind": "evidence", "text": "Realized, not expected: in Nov 1-Dec 1 the misses left $659 on the table and dodged $1,447 of losers (the Nov 10-13 "
                                         "outage happened to skip 7 losers); the PC audit's 3 missed trades Oct 19-Dec 2 were losers too (-$580 in the "
                                         "backtest). Luck, not a plan; the expected cost above is what to budget."},
            {"kind": "unverified", "text": "Blips are counted from the cloud's 3-hourly finder rounds and the hourly watch, so short ones before Dec 8 may be "
                                           "missed; the PC's own FEED STALE log is not in the repo."},
        ]
    out = {"v": 1, "lane": "litbase", "title": "LIT baseline: 1m vs 5m, every year, late entries, slump check",
           "generated": res["generated"], "status": "done",
           "headline": f"LIT's 2026 profit comes mostly ({sh_res}%) from 1-minute entries that cannot be tested before 2026; on 5-minute "
                       f"bars the same rules made {_m(b['per_month'])}/mo in 2026 and {_m(c['per_month'])}/mo in 2021-25.",
           "verdict": "PROMISING BUT UNVALIDATED",
           "cards": cards,
           "tables": [
               {"title": "Every period: 5m-only LIT vs the live 1m-entry LIT (costs in, LIT size rule)",
                "columns": ["Period", "Trades (5m)", "Trades/wk (5m)", "PF (5m)", "Net (5m)", "$/mo (5m)", "Max DD (5m)", "PF (1m)",
                            "Net (1m)", "$/mo (1m)"], "rows": yr},
               {"title": "Side by side: 2026 1m vs 2026 5m vs 2021-25 5m",
                "columns": ["Measure", "1m 2026", "5m 2026", "1m Jul-Dec", "5m Jul-Dec", "5m 2021-25"], "rows": side},
               {"title": "Where the 2026 vs history gap comes from ($ a month)",
                "columns": ["Part", "$/mo", "Share", "90% range"], "rows": att},
               {"title": "Late entries: change vs entering on time if every entry came this late (minus = money lost)",
                "columns": ["Delay", "2026 $/mo", "2026 $/trade", "Jan-Jun $/mo", "Jul-Dec $/mo", "2021-25 $/mo (5m)"], "rows": dl},
               {"title": "What a 5-minute feed gap costs (the bot skips entries seen > 90 s late)",
                "columns": ["Span", "Gaps fall", "Chance a gap hides an entry", "Trades/mo", "Missed/mo", "Avg trade", "Cost/mo"],
                "rows": [[r["period"], r["where"], f"{100 * r['p_entry_hit']:.1f}%", r["trades_month"], r["missed_trades_month"],
                          _m(r["exp_per_trade"]), f"${r['cost_month_skip']}"] for r in gc]},
               {"title": "LIT slump (Oct 17-Dec 3, 10 trades, " + _m(sl["observed"]["net"]) + ") vs the 2026 backtest",
                "columns": ["Compared with", "Chance of a run this bad ($)", "By R", "0 real winners", "Worst 10-trade run seen there",
                            "Typical month DD", "Bad month DD (1 in 20)", "Losing months"],
                "rows": [[nm, _pc(v["p_usd_le_obs"]), _pc(v["p_r_le_obs"]), _pc(v["p_wins_half_r_le_obs"]), _m(v["worst_run_usd"]),
                          _m(v["month_dd_median"]), _m(v["month_dd_p95"]), _pc(v["p_month_lose"])] for nm, v in sl["refs"].items()]},
               {"title": "'LIT is probably broken' lines: sum of the last N trades in R (R = the trade's $ / its planned $ risk)",
                "columns": ["Last N trades", "RED (probably broken) below", "AMBER below", "RED in $ (LIT size rule)",
                            "RED fired in the Jan 1-Oct 16 backtest", "Now", "Status"],
                "rows": [[N, f"{v['red_r']:+}R", f"{v['amber_r']:+}R", _m(v["red_usd"]),
                          f"{v['backtest_red_episodes']} time(s) ({v['backtest_windows_red']} of {v['backtest_windows']} windows)",
                          f"{v['sum_r']:+}R ({_m(v['net'])}) since {v['from']}", v["status"]] for N, v in sn.items()]},
           ] + ([
               {"title": "ATLAS entry delay per member ($ a month at $500 a trade, one account; change vs on time)",
                "columns": ["Member", "On time 2026", "1 bar late 2026", "2 bars late 2026", "1 bar late Jul-Dec", "1 bar late 2021-25", "PF on time 2021-25"],
                "rows": [[fg["atlas_delay"][k]["label"], _m(fg["atlas_delay"][k]["late0"]["2026 all"]["usd_month_500"]),
                          _m(fg["atlas_delay"][k]["late1"]["2026 all"]["chg_usd_month_500"]), _m(fg["atlas_delay"][k]["late2"]["2026 all"]["chg_usd_month_500"]),
                          _m(fg["atlas_delay"][k]["late1"]["2026 Jul 1-Dec 3"]["chg_usd_month_500"]),
                          _m(fg["atlas_delay"][k]["late1"]["2021-25"]["chg_usd_month_500"]), fg["atlas_delay"][k]["late0"]["2021-25"]["pf"]]
                         for k in AD]},
               {"title": "Model before measuring (5 five-minute gaps a day): missed trades a month, low case / high case",
                "columns": ["Strategy", "Trades / month", "Chance a gap hides an entry", "Missed / month", "$ per R", "Cost / month"],
                "rows": [[r["strategy"], f"{r['trades_month'][0]}-{r['trades_month'][1]}", f"{100 * r['p_hidden'][0]:.1f}-{100 * r['p_hidden'][1]:.1f}%",
                          f"{r['missed_month'][0]}-{r['missed_month'][1]}", (f"${r['usd_per_r'][0]:,.0f}" if r['usd_per_r'][0] == r['usd_per_r'][1] else f"${r['usd_per_r'][0]:,.0f}-${r['usd_per_r'][1]:,.0f}"),
                          f"${r['cost_month'][0]:,}-${r['cost_month'][1]:,}"] for r in fg["rows"]] +
                        [["Fleet total", "", "", "", "", f"${fg['total_month'][0]:,}-${fg['total_month'][1]:,}"]]},
           ] if fg else []) + ([
               {"title": "Measured feed and bot events in the trading window (02:00-15:30 ET), Oct 19 - Dec 9 2026",
                "columns": ["Day", "What", "Window minutes lost", "Source"],
                "rows": [[e["day"], e["what"], e["min"] if e["min"] is not None else "unknown", e["src"]] for e in fe["events"]]},
               {"title": "What gaps and outages cost the fleet a month (measured inputs, backtest money)",
                "columns": ["Bucket", "Measured", "Cost / month (range)", "Central"],
                "rows": [["Bot down / frozen / not armed in session", f"{_pc(fe['outages']['share'][0])}-{_pc(fe['outages']['share'][1])} of session time",
                          f"${fe['outages']['cost_month'][0]:,}-${fe['outages']['cost_month'][1]:,}", f"${fe['central']['outages']:,}"],
                         ["Short FEED STALE blips (7-22 min blind each)", f"{fe['blips']['early_rate_day']}/day to Dec 7, {fe['blips']['recent_rate_day']}/day Dec 8-9",
                          f"${fe['blips']['cost_month'][0]:,}-${fe['blips']['cost_month'][1]:,}", f"${fe['central']['blips']:,}"],
                         ["Bar / order latency", f"median {fe['latency']['median_s']} s (3-5 s)", f"~${fe['latency']['slip_usd_month']}", f"${fe['latency']['slip_usd_month']}"],
                         ["Total", "", f"${fe['total_month'][0]:,}-${fe['total_month'][1]:,}", f"${sum(fe['central'].values()):,}"]]},
           ] if fe else []) + ([
               {"title": "LIT live ledger: every certain live LIT trade (lit_live_ledger.csv has all live rows, ATLAS and uncertain ones too)",
                "columns": ["Day", "Entry (ET)", "Side", "R", "$ (all accounts)", "Accounts", "R from"],
                "rows": [[s_["day"], s_["entry_et"], s_["side"], s_["r"], _m(s_["usd"]), ", ".join(s_["accounts"]), s_["r_from"]] for s_ in sig]},
           ] if sig else []),
           "findings": findings,
           "next": ["Pull NQ 1-minute history 2021-25 on the PC (research/aegis/litbase/DATA_REQUEST.md: contracts, format, checks, "
                    "fixed verdict rule), then run tools/aegis_litbase.py --ltf NQNT: the only way to validate the 1m entry outside 2026.",
                    "Put the LIT lines on the Board / R04 health monitor (next 10 trades below -4.2R = probably broken, last 20 below "
                    "-1.3R = watch) and keep a LIT-only live ledger so they run on real fills, not the backtest twin.",
                    "Send the PC's own FEED STALE / uptime log to the repo daily (the cloud only samples it) and let ARGUS page the owner within "
                    "5 minutes of a down or frozen bot in session: outages are ~95% of the measured gap cost.",
                    "Paper-track the 5m-only shadow of every live LIT signal (R04 health monitor) so live 1m vs 5m can be compared going forward."],
           "files": ["research/aegis/litbase/LIT_BASELINE.md", "research/aegis/litbase/PREREG.md", "research/aegis/litbase/results.json",
                     "research/aegis/litbase/periods.csv", "research/aegis/litbase/delay.csv", "research/aegis/litbase/matched_2026.csv",
                     "research/aegis/litbase/atlas_delay.json", "research/aegis/litbase/DATA_REQUEST.md",
                     "research/aegis/litbase/lit_live_ledger.csv", "research/aegis/litbase/lines.json", "tools/aegis_lit_ledger.py",
                     "tools/nt_hist_1m.py", "tests/test_nt_hist_1m.py",
                     "tools/aegis_litbase.py", "tools/aegis_atlasdelay.py"]}
    os.makedirs(os.path.dirname(WEB), exist_ok=True)
    with open(WEB, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
