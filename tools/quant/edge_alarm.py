"""Edge alarm (2026-12-20, lane day-1220-quant-edge): a sequential test on each bot's OWN trades. A WARNING, never a switch.

tools/edge_health.py watches the MARKET (2026-kind vs 2021-25-like). This is the other half: do the bot's own trade results still
look like its 2026 backtest, or like its 2021-25 backtest (about $0)? Pre-registered in research/quant/edge/PREREG.md.

How (v2, the one used; PREREG addendum 3): Gaussian SPRT on each trade's net R (capped to [-1.5, 8]). "Edge" mean m1 = the bot's
2026 Jan 1 - Oct 16 backtest mean R, "no edge" mean m0 = its 2021-11..2025-12 mean, s = pooled sd. Each trade adds
LLR = (m1 - m0) / s^2 x (r - (m1 + m0) / 2), so a winner pushes toward "edge" and a loser toward "2021-25" (it is about money).
  sum >= +A -> "still the 2026 edge"; sum <= -A -> "looks like 2021-25"; between -> "too early to tell".
A is the smallest value on a grid with <= 10% wrong decisions both ways within 100 trades in the simulation. A one-sided CUSUM
on -LLR (toward 2021-25) keeps watching after a decision; its h is the smallest on a grid with <= 10% false alarms per 100 trades
drawn from the 2026 trades. Error rates are measured by simulation (cross-fit: model from one half of the trades, paths drawn
from the other half; iid and 5-trade blocks), not taken from theory.
v1 (6 bins of R by shape) failed its calibration and read a -6.7R run as "toward edge": kept as shape_* for the record only.

    python -X utf8 tools/quant/edge_alarm.py --build      # reference + calibration -> research/quant/edge/alarm_ref.json
    python -X utf8 tools/quant/edge_alarm.py              # status on the replayed fresh window + the public live trades
tools/edge_health.py imports status_block() and writes it under "own_alarm" in research/lab/edge_health.json (no account ids).
Pure numpy + pandas.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF = os.path.join(ROOT, "research", "quant", "edge", "alarm_ref.json")
EDGES = (-0.75, -0.15, 0.15, 1.5, 4.0)          # bins: (<=-0.75] (-0.75,-0.15] (-0.15,0.15] (0.15,1.5] (1.5,4] (>4)
BIN_NAMES = ("stop-out", "partial loss", "breakeven", "small win", "2-4R win", "big win")
ALPHA = BETA = 0.10
UPPER = math.log((1 - BETA) / ALPHA)            # +2.197 (v1 only; v2 picks A by simulation)
LOWER = math.log(BETA / (1 - ALPHA))            # -2.197
H_GRID = tuple(round(x, 2) for x in np.arange(1.0, 12.01, 0.25))
A_GRID = tuple(round(x, 2) for x in np.arange(1.0, 6.01, 0.25))
CAP = (-1.5, 8.0)
FA_MAX, HORIZON = 0.10, 100
EDGE_SPAN = ("2026-01-01", "2026-10-16")
NOEDGE_SPAN = ("2021-10-01", "2025-12-31")
FRESH_FROM = "2026-10-17"


# ------------------------------------------------------------------ core
def bins(r) -> np.ndarray:
    """bin index 0..5 of each net R"""
    r = np.asarray(r, float)
    return np.searchsorted(np.asarray(EDGES), r, side="left")


def fit(edge_r, noedge_r) -> dict:
    """bin shares (+1 smoothing) and the per-bin LLR"""
    ce = np.bincount(bins(edge_r), minlength=6) + 1.0
    cn = np.bincount(bins(noedge_r), minlength=6) + 1.0
    pe, pn = ce / ce.sum(), cn / cn.sum()
    llr = np.log(pe) - np.log(pn)
    return {"p_edge": pe.round(4).tolist(), "p_noedge": pn.round(4).tolist(), "llr": llr.round(4).tolist(),
            "kl_edge": round(float((pe * llr).sum()), 4), "kl_noedge": round(float(-(pn * llr).sum()), 4)}


def llr_of(r, model) -> np.ndarray:
    """per-trade LLR: v2 (kind 'mean', linear in R) or v1 (bins)"""
    if model.get("kind") == "mean":
        return model["slope"] * (np.clip(np.asarray(r, float), *CAP) - model["mid"])
    return np.asarray(model["llr"], float)[bins(r)]


def fit_mean(edge_r, noedge_r) -> dict:
    e, n = np.clip(np.asarray(edge_r, float), *CAP), np.clip(np.asarray(noedge_r, float), *CAP)
    m1, m0 = float(e.mean()), float(n.mean())
    s2 = float((((e - m1) ** 2).sum() + ((n - m0) ** 2).sum()) / (len(e) + len(n) - 2))
    kl = (m1 - m0) ** 2 / (2 * s2)
    return {"kind": "mean", "m1": round(m1, 4), "m0": round(m0, 4), "sd": round(math.sqrt(s2), 4),
            "slope": (m1 - m0) / s2, "mid": (m1 + m0) / 2, "kl_edge": round(kl, 4), "kl_noedge": round(kl, 4)}


def sprt(llr, upper=UPPER, lower=LOWER) -> dict:
    """one Wald SPRT from the first trade: decision, the trade index it was reached at, the running sum"""
    s = np.cumsum(np.asarray(llr, float))
    for i, v in enumerate(s):
        if v >= upper:
            return {"decision": "edge", "at": i + 1, "sum": round(float(v), 3)}
        if v <= lower:
            return {"decision": "noedge", "at": i + 1, "sum": round(float(v), 3)}
    return {"decision": None, "at": None, "sum": round(float(s[-1]), 3) if len(s) else 0.0}


def cusum(llr, h) -> dict:
    """one-sided CUSUM toward 'no edge': S = max(0, S - llr); alarm when S >= h"""
    s, peak = 0.0, 0.0
    for i, v in enumerate(np.asarray(llr, float)):
        s = max(0.0, s - v)
        peak = max(peak, s)
        if s >= h:
            return {"alarm": True, "at": i + 1, "s": round(s, 3), "h": h}
    return {"alarm": False, "at": None, "s": round(s, 3), "h": h}


def _paths(src, n_paths, horizon, rng, block):
    src = np.asarray(src, float)
    if block <= 1:
        return src[rng.integers(0, len(src), size=(n_paths, horizon))]
    nb = -(-horizon // block)
    st = rng.integers(0, len(src), size=(n_paths, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]) % len(src)
    return src[idx.reshape(n_paths, -1)[:, :horizon]]


def _sprt_paths(L, upper=UPPER, lower=LOWER):
    s = np.cumsum(L, axis=1)
    up, lo = s >= upper, s <= lower
    first_up = np.where(up.any(1), up.argmax(1), 10 ** 9)
    first_lo = np.where(lo.any(1), lo.argmax(1), 10 ** 9)
    dec = np.where(first_up < first_lo, 1, np.where(first_lo < first_up, -1, 0))
    at = np.minimum(first_up, first_lo) + 1
    return dec, at


def _cusum_paths(L, h):
    S = np.zeros(L.shape[0])
    hit = np.full(L.shape[0], 10 ** 9)
    for j in range(L.shape[1]):
        S = np.maximum(0.0, S - L[:, j])
        new = (S >= h) & (hit == 10 ** 9)
        hit[new] = j + 1
    return hit


def pick_a(edge_r, noedge_r, runs=2000, horizon=HORIZON, seed=5, block=5):
    """v2: the smallest A on A_GRID with both wrong-decision rates <= ALPHA (cross-fit, block paths)"""
    rng = np.random.default_rng(seed)
    e, n = np.asarray(edge_r, float), np.asarray(noedge_r, float)
    Ls = {"edge": [], "noedge": []}
    for a, b in ((0, 1), (1, 0)):
        m = fit_mean(e[a::2], n[a::2])
        for key, src in (("edge", e[b::2]), ("noedge", n[b::2])):
            Ls[key].append(llr_of(_paths(src, runs // 2, horizon, rng, block), m))
    Le, Ln = np.concatenate(Ls["edge"]), np.concatenate(Ls["noedge"])
    for A in A_GRID:
        de, _ = _sprt_paths(Le, A, -A)
        dn, _ = _sprt_paths(Ln, A, -A)
        if (de == -1).mean() <= ALPHA and (dn == 1).mean() <= BETA:
            return A
    return A_GRID[-1]


def calibrate(edge_r, noedge_r, runs=2000, horizon=HORIZON, seed=7, kind="mean", A=None) -> dict:
    """cross-fit simulation: fit on even/odd half, draw paths from the other half; iid and 5-trade blocks"""
    rng = np.random.default_rng(seed)
    e, n = np.asarray(edge_r, float), np.asarray(noedge_r, float)
    up, lo = (A, -A) if A else (UPPER, LOWER)
    fitter = fit_mean if kind == "mean" else fit
    out = {"A": up}
    for block in (1, 5):
        rec = {"edge": {"dec": [], "at": []}, "noedge": {"dec": [], "at": []}, "cus_e": {h: [] for h in H_GRID}, "cus_n": {h: [] for h in H_GRID}}
        for a, b in ((0, 1), (1, 0)):
            m = fitter(e[a::2], n[a::2])
            for key, src in (("edge", e[b::2]), ("noedge", n[b::2])):
                P = _paths(src, runs // 2, horizon, rng, block)
                L = llr_of(P, m)
                d, at = _sprt_paths(L, up, lo)
                rec[key]["dec"].append(d)
                rec[key]["at"].append(at)
                for h in H_GRID:
                    rec["cus_e" if key == "edge" else "cus_n"][h].append(_cusum_paths(L, h))
        de, ae = np.concatenate(rec["edge"]["dec"]), np.concatenate(rec["edge"]["at"])
        dn, an = np.concatenate(rec["noedge"]["dec"]), np.concatenate(rec["noedge"]["at"])
        h_pick = None
        for h in H_GRID:
            fa = float((np.concatenate(rec["cus_e"][h]) <= horizon).mean())
            if fa <= FA_MAX:
                h_pick = h
                break
        hn = np.concatenate(rec["cus_n"][h_pick]) if h_pick else None
        out["iid" if block == 1 else "block5"] = {
            "sprt_when_2026_edge": {"says_edge": round(float((de == 1).mean()), 3), "says_noedge_WRONG": round(float((de == -1).mean()), 3),
                                    "undecided_after_100": round(float((de == 0).mean()), 3),
                                    "median_trades_to_decide": float(np.median(ae[de != 0])) if (de != 0).any() else None},
            "sprt_when_2021_25": {"says_noedge": round(float((dn == -1).mean()), 3), "says_edge_WRONG": round(float((dn == 1).mean()), 3),
                                  "undecided_after_100": round(float((dn == 0).mean()), 3),
                                  "median_trades_to_decide": float(np.median(an[dn != 0])) if (dn != 0).any() else None},
            "cusum_h": h_pick,
            "cusum_false_alarm_per_100_when_2026": round(float((np.concatenate(rec["cus_e"][h_pick]) <= horizon).mean()), 3) if h_pick else None,
            "cusum_detects_2021_25_within_100": round(float((hn <= horizon).mean()), 3) if hn is not None else None,
            "cusum_median_delay_trades": float(np.median(hn[hn <= horizon])) if hn is not None and (hn <= horizon).any() else None}
    return out


# ------------------------------------------------------------------ status
def _tpw(ref_bot):
    return ref_bot.get("trades_per_week_2026") or 3.0


def status(r_seq, ref_bot: dict, start: str | None = None) -> dict:
    """the plain status for one bot from its trade R sequence (oldest first)"""
    r = np.asarray([x for x in r_seq if x is not None and np.isfinite(x)], float)
    m = ref_bot["model"]
    A = ref_bot.get("A") or UPPER
    ll = llr_of(r, m)
    sp = sprt(ll, A, -A)
    h = ref_bot["calibration"]["block5"]["cusum_h"] or ref_bot["calibration"]["iid"]["cusum_h"]
    cs = cusum(ll, h)
    s = sp["sum"] if sp["decision"] is None else float(np.cumsum(ll)[sp["at"] - 1])
    tpw = _tpw(ref_bot)
    need_edge = max(0, math.ceil((A - s) / m["kl_edge"])) if sp["decision"] is None else 0
    need_noedge = max(0, math.ceil((s + A) / m["kl_noedge"])) if sp["decision"] is None else 0
    if sp["decision"] == "edge":
        verdict = "still the 2026 edge"
    elif sp["decision"] == "noedge":
        verdict = "looks like 2021-25"
    else:
        verdict = "too early to tell"
    line = {"still the 2026 edge": f"{len(r)} trades: the results match the 2026 backtest (decided at trade {sp['at']}).",
            "looks like 2021-25": f"{len(r)} trades: the results look like the 2021-25 backtest, where it made about $0 (decided at trade {sp['at']}).",
            "too early to tell": (f"{len(r)} trades: not enough yet. About {need_edge} more trades (~{math.ceil(need_edge / tpw)} weeks) to confirm the "
                                  f"2026 edge if it trades like 2026, or about {need_noedge} more (~{math.ceil(need_noedge / tpw)} weeks) to call it "
                                  "2021-25-like if it trades like that.")}[verdict]
    counts = np.bincount(bins(r), minlength=6).tolist() if len(r) else [0] * 6
    return {"verdict": verdict, "line": line, "from": start, "A": A, "trades": int(len(r)), "sum_r": round(float(r.sum()), 2) if len(r) else 0.0,
            "llr_sum": round(float(np.sum(ll)), 3), "sprt": sp, "cusum": {**cs, "alarm_text": "CUSUM alarm: drifting to 2021-25" if cs["alarm"] else "no CUSUM alarm"},
            "more_trades_to_confirm_edge": need_edge, "more_trades_to_call_2021_25": need_noedge, "bins": dict(zip(BIN_NAMES, counts)),
            "warning_only": True}


def load_ref(path=REF) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def status_block(seqs: dict, ref: dict | None = None, source: str = "") -> dict:
    """{bot: [(day, r), ...]} -> the JSON block edge_health writes as "own_alarm" (bot names only, no account ids)"""
    ref = ref or load_ref()
    out = {"what": "Edge alarm on the bots' OWN trades (SPRT + CUSUM on net R per trade, 2026 backtest mean vs 2021-25 backtest mean). A WARNING only: "
                   "it switches nothing.", "source": source, "alpha": ALPHA, "beta": BETA, "bots": {}}
    for bot, rows in seqs.items():
        rows = sorted(rows)
        if bot not in ref["bots"]:
            continue
        st = status([r for _, r in rows], ref["bots"][bot], rows[0][0] if rows else None)
        st["to"] = rows[-1][0] if rows else None
        out["bots"][bot] = st
    return out


# ------------------------------------------------------------------ build + run
def _trades():
    import pandas as pd
    return pd.read_csv(os.path.join(ROOT, "research", "quant", "edge", "trades_all.csv.gz"))


def build(runs=2000) -> dict:
    T = _trades()
    ref = {"v": 1, "what": "edge alarm reference (v2 mean-R SPRT; v1 bin shares kept as shape_v1_rejected): 2026 Jan 1-Oct 16 (edge) vs 2021-11..2025-12 (no edge) + simulated error rates",
           "cap": list(CAP), "bins": {"edges": list(EDGES), "names": list(BIN_NAMES)}, "bots": {}}
    for bot in ("LIT", "ATLAS"):
        t = T[T["bot"] == bot]
        e = t[(t["day"] >= EDGE_SPAN[0]) & (t["day"] <= EDGE_SPAN[1])]["r"].values
        n = t[(t["day"] >= NOEDGE_SPAN[0]) & (t["day"] <= NOEDGE_SPAN[1])]["r"].values
        import pandas as pd
        wk = len(pd.bdate_range(*EDGE_SPAN)) / 5.0
        A = pick_a(e, n, runs=runs)
        ref["bots"][bot] = {"n_edge": int(len(e)), "n_noedge": int(len(n)), "trades_per_week_2026": round(len(e) / wk, 2),
                            "mean_r_edge": round(float(e.mean()), 3), "mean_r_noedge": round(float(n.mean()), 3),
                            "A": A, "model": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in fit_mean(e, n).items()},
                            "calibration": calibrate(e, n, runs=runs, A=A),
                            "shape_v1_rejected": {"model": fit(e, n), "calibration": calibrate(e, n, runs=runs, kind="bins")}}
    os.makedirs(os.path.dirname(REF), exist_ok=True)
    with open(REF, "w", encoding="utf-8") as fh:
        json.dump(ref, fh, indent=1)
    return ref


def live_seqs():
    """the public live trades file: one row per bot + entry minute + side (several accounts fill one signal; R averaged)"""
    with open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    g = {}
    for t in d.get("trades", []):
        if t.get("src") != "live":
            continue
        g.setdefault((t["bot"], t["day"], int(t["t"]), t["side"]), []).append(float(t["r"]))
    out = {}
    for (bot, day, tt, _), rs in sorted(g.items(), key=lambda x: x[0][2]):
        out.setdefault(bot, []).append((day, float(np.mean(rs))))
    return out


def replay_seqs(start=FRESH_FROM):
    T = _trades()
    T = T[T["day"] >= start].sort_values("entry_t")
    return {bot: list(zip(T[T["bot"] == bot]["day"], T[T["bot"] == bot]["r"])) for bot in ("LIT", "ATLAS")}


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if "--build" in a or not os.path.exists(REF):
        ref = build()
        for bot, b in ref["bots"].items():
            print(bot, b["n_edge"], b["n_noedge"], "A", b["A"], b["model"], json.dumps(b["calibration"], indent=1))
            print("  v1 rejected:", json.dumps(b["shape_v1_rejected"]["calibration"]["block5"]))
    ref = load_ref()
    res = {"replay_fresh": status_block(replay_seqs(), ref, "backtest replay of the live settings, 2026-10-17 on"),
           "live_public": status_block(live_seqs(), ref, "tools/web_public/trading/trades.json src=live (real fills)")}
    with open(os.path.join(ROOT, "research", "quant", "edge", "alarm_status.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    for k, v in res.items():
        for bot, s in v["bots"].items():
            print(f"{k:13s} {bot:6s} {s['verdict']:20s} n={s['trades']} sumR={s['sum_r']} llr={s['llr_sum']} cusum={s['cusum']['s']}/{s['cusum']['h']} | {s['line']}")
    return res


if __name__ == "__main__":
    main()
