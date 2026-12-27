"""s-lit part D: every 2026 LIT trade walked again from data/NQ_1m.csv by separate code; stress; live vs replay; 1m vs 5m gap.
The setup itself (time, side, limit, stop, target band) comes from the replay's candidate list; fill, confirmation, size, stop, breakeven,
15-minute cut, target and flat time are re-done here from the raw bars.   python -X utf8 research/wave26/s-lit/rebuild.py -> rebuild.json"""
import csv, json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import study as S  # noqa: E402  (also chdirs to the repo root)
lit, LIVE = S.lit, S.LIVE
b = pd.read_csv("data/NQ_1m.csv").drop_duplicates("time").sort_values("time")
T_ = b["time"].to_numpy(np.int64); O, H, L, C = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
et = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York"); MOD = (et.dt.hour * 60 + et.dt.minute).to_numpy()
TK = 0.25


def size(risk):
    return min(40, int(math.floor((800 if risk <= 20 else 16000 / risk) / (risk * 2) + 1e-9)))


def walk(z, qty=None, late=0, x_in=0, x_out=0, gap=False):
    """One setup in direction space. late = minutes after the model's fill bar; x_in / x_out = extra ticks; gap = a stop jumped over fills at the open."""
    d = z["dir"]; o, c = d * O, d * C; h, l = (H, L) if d == 1 else (-L, -H)
    limit = min(float(z["ref_d"]), z["trig_c"]); stop = z["ext_d"] - TK
    band = min(x for x in lit.targets_x(S.M, z, LIVE)["vix"] if x + z["entry_d"] - limit >= 1.5 * (limit - stop)) + z["entry_d"]
    cancel = min(band, limit + 8 * (limit - stop)); t0 = int(z["entry_t"]); i = int(np.searchsorted(T_, t0)); tap = None; f = None
    while i < len(T_) - 1 and MOD[i] < 955:
        if tap is None and T_[i] >= t0 + 1800 or l[i] <= stop:
            return None
        if tap is None:
            if l[i] <= limit: tap = i
            elif h[i] >= cancel: return None
        if tap is not None:
            if i - tap > LIVE["cisd1m"]:
                return None
            low = tap + int(np.argmin(l[tap:i + 1])); j = low            # last run of down closes into the low (at most 3 bars back)
            while j > low - 3 and c[j] >= o[j]: j -= 1
            if c[j] < o[j]:
                while c[j - 1] < o[j - 1] and j > low - 30: j -= 1
                if i > low and c[i] > o[j]:
                    f = i + 1; break
        i += 1
    if f is None:
        return None
    if late:
        if l[f:f + late].min() <= stop: return None
        f += late
    e = o[f] + TK * (1 + x_in); risk = e - stop; dist = cancel - e
    if risk <= 0 or dist < 1.5 * risk: return None
    q = size(risk) if qty is None else qty
    if q < 1: return None
    tg = e + min(dist, 8 * risk); cur, be, best, ex, kind = stop, False, 0., None, None
    for k in range(f, len(T_)):
        if k > f and T_[k] - T_[k - 1] > 2700 and (MOD[k] >= 1080 or T_[k] - T_[k - 1] > 7200):      # early close: out at the last bar
            ex, kind = c[k - 1] - TK * (1 + x_out), "EOD"; break
        if l[k] <= cur:
            px = min(cur, o[k]) if gap and k > f else cur; ex, kind = px - TK * (1 + x_out), "BE" if be else "STOP"; break
        best = max(best, (h[k] - e) / risk)
        if h[k] >= tg: ex, kind = tg, "TARGET"; break
        if not be and h[k] >= e + risk: cur, be = e + LIVE["be_off"], True
        if MOD[k] >= 955: ex, kind = c[k] - TK * (1 + x_out), "EOD"; break
        if k - f == LIVE["t_check"]["at"] - 1 and best < .5 and (c[k] - e) / risk <= -.3:
            ex, kind = o[k + 1] - TK * (1 + x_out), "CUT"; break
    usd = q * ((ex - e - TK - (TK if kind != "TARGET" else 0)) * 2 - 1.90)   # same cost overlay as the base
    return {"entry_t": int(T_[f]), "entry": e * d, "exit": ex * d, "kind": kind, "q": q, "risk": risk, "usd": usd, "r": (ex - e) / risk}


def tot(rows):
    out = {}
    for sp in ("H1", "H2", "FRESH"):
        p = np.array([x["usd"] for x in rows if S.span(x["day"]) == sp]); gl = -p[p < 0].sum()
        out[sp] = {"n": len(p), "net": round(float(p.sum())), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None}
    return out


def main():
    Z = {S.key(z): z for z in S.C}; T = [t for t in S.R.costed(S.R.F.run(dict(LIVE), sessions=S.ALL)) if t["day"] >= "2026"]
    T5 = [t for t in S.R.costed(S.R.F.run({**LIVE, "tf": "5m"}, sessions=S.ALL)) if t["day"] >= "2026"]
    out = {"trades": len(T), "on_1m": sum(t["tf"] == 1 for t in T)}; bad, same = [], 0; T1 = [t for t in T if t["tf"] == 1]
    kinds = {}
    for t in T1:
        m = walk(Z[(t["day"], int(t["i"]), int(t["dir"]))], int(t["qty"])); kinds[t["exit"]] = kinds.get(t["exit"], 0) + 1
        ok = m and m["entry_t"] == t["entry_t"] and abs(m["entry"] - t["entry_px"]) < .01 and abs(m["usd"] - t["pnl"]) < 1
        same += bool(ok)
        if not ok: bad.append({"day": t["day"], "engine": [t["entry_t"], t["entry_px"], t["exit"], t["pnl"]], "mine": m and [m["entry_t"], m["entry"], m["kind"], round(m["usd"], 2)]})
    out.update(identical=same, checked=len(T1), engine_exits=kinds, differs=bad)
    half = {(t["day"], int(t["i"])): t["half"] for t in T1}
    def stress(**k):
        r = []
        for t in T1:
            m = walk(Z[(t["day"], int(t["i"]), int(t["dir"]))], int(t["qty"]), **k)
            if m: r.append({**m, "day": t["day"]})
        return tot(r)
    out["stress"] = {"base": stress(), "stop gaps fill at the open": stress(gap=True), "1 minute late": stress(late=1), "2 minutes late": stress(late=2),
                     "+1 tick each side": stress(x_in=1, x_out=1), "+2 ticks each side": stress(x_in=2, x_out=2), "2 minutes late, +2 ticks, gaps": stress(late=2, x_in=2, x_out=2, gap=True)}
    # 1m against 5m, setup by setup
    k1, k5 = ({(t["day"], int(t["i"]), int(t["dir"])): t for t in X} for X in (T, T5)); g = {}
    for sp in ("H1", "H2", "FRESH"):
        a = {k for k in k1 if S.span(k[0]) == sp}; c = {k for k in k5 if S.span(k[0]) == sp}; both = a & c
        g[sp] = {"both": [len(both), round(sum(k1[k]["pnl"] for k in both)), round(sum(k5[k]["pnl"] for k in both))], "only_1m": [len(a - c), round(sum(k1[k]["pnl"] for k in a - c))],
                 "only_5m": [len(c - a), round(sum(k5[k]["pnl"] for k in c - a))],
                 "both_median_risk_pts_1m_5m": [float(np.median([X[k]["risk_pts"] for k in both])) for X in (k1, k5)]}
    out["one_min_vs_five_min"] = g
    # bot trades (public d-review file) against the replay: ticks and R only
    # the bot trades file is private (out of the public repo since 12-26): without it this one comparison is left out, and said so
    fills = "research/discretion/d-review/trades_labeled.csv"
    if not os.path.exists(fills):
        out["live_vs_replay"] = None; return out                          # rebuild.json (made with the file) is not overwritten
    rows = [r for r in csv.DictReader(open(fills, encoding="utf-8")) if r["bot"] == "LIT" and r["src"] != "backtest"]; lv = []
    for r in rows:
        d = 1 if r["side"].upper().startswith("L") else -1; c = [t for t in T if t["day"] == r["day"] and t["dir"] == d]
        x = {"src": r["src"], "day": r["day"], "exit": r["exit"], "R": float(r["R"]) if r["R"] else None, "matched": bool(c)}
        if c:
            t = c[0]; off = float(r["stop"]) - t["stop_px"]; off = round(off * 4) / 4        # roll offset sits in both prices: compare the stop distance
            x.update(replay_exit=t["exit"], replay_R=round(float(t["r"]), 2), entry_worse_ticks=round(((float(r["entry"]) - float(r["stop"])) - (t["entry_px"] - t["stop_px"])) * d / TK, 1), level_offset=off)
        lv.append(x)
    # Dec 22 04:10 is an ATLAS signal that the review file labels LIT (STATE.md, 12-22 and 12-25 notes): counted apart. Counts only, no single fills.
    real = [x for x in lv if x["day"] != "2026-12-22"]; m = [x for x in real if x["matched"]]
    out["live_vs_replay"] = {"lit_fills": len(real), "in_replay": len(m), "same_exit": sum(x["exit"] == x["replay_exit"] for x in m), "worst_entry_ticks": max(x["entry_worse_ticks"] for x in m),
                             "biggest_R_gap": round(max(abs(x["R"] - x["replay_R"]) for x in m), 2), "mislabelled_atlas_fills": len(lv) - len(real)}
    json.dump(out, open(os.path.join(HERE, "rebuild.json"), "w"), indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)); return out


if __name__ == "__main__":
    for k, v in main().items():
        print(k, json.dumps(v, default=str) if not isinstance(v, (list, dict)) or k in ("engine_exits",) else ""); 
        if isinstance(v, (list, dict)) and k != "engine_exits":
            for x in (v.items() if isinstance(v, dict) else v): print("   ", x)
