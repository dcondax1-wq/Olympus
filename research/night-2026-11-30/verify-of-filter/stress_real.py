"""Verify lane: stress the real-tick ATLAS F4 (dead-band, leave-one-out, cost +1/+2 ticks, variants). Read-only on the repo."""
import json, sys, itertools
import numpy as np
sys.argv = ["x"]
sys.path.insert(0, "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/verify-of-filter")
import run_copy as R
T = R.load_trades()
A = [z for z in T if z["s"] == "ATLAS"]
for z in A:
    z["f"] = R.features(z)
ALLB = R.ALLB
out = {}
def legvol(z):
    f = z["f"]; e = z["t"]
    done = ALLB[(ALLB.t + 300 <= e) & (ALLB.t >= e - 6 * 3600)]
    si = ALLB.index[ALLB.t == f["sweep_bar_t"]][0]
    leg = ALLB.loc[si + 1:done.index[-1]] if si < done.index[-1] else ALLB.iloc[0:0]
    return float(leg.vol.sum()), float(leg.delta.sum()), done, si
rows = []
for z in A:
    v, d, done, si = legvol(z)
    last = done.iloc[-1]
    rows.append(dict(day=z["day"], member=z["member"], dir=z["dir"], r=z["r"], risk=z["risk_pts"], leg=d, legvol=v,
                     share=(d / v if v else 0.0), last_delta=float(last.delta), sweep_delta=float(ALLB.loc[si].delta),
                     incl_sweep=float(ALLB.loc[si:done.index[-1]].delta.sum()), bars=z["f"]["bars_to_entry"]))
out["skipped_detail"] = [dict(r, share=round(r["share"], 4)) for r in rows if r["leg"] * r["dir"] < 0]
SESSA = len(R.span_sess(R.A0, R.A1)); SESSB = len(R.span_sess("2026-10-27", R.B1))
def gain(skipfn, extra_ticks=0):
    g = {"A": 0.0, "B": 0.0}; n = 0
    for r in rows:
        if skipfn(r):
            n += 1
            rr = r["r"] - extra_ticks * 2 * 0.25 / r["risk"]
            g["A" if r["day"] <= R.A1 else "B"] -= rr * 250
    return dict(n=n, A_mo=round(g["A"] / (SESSA / 21)), B_mo=round(g["B"] / (SESSB / 21)))
F4 = lambda r: r["leg"] * r["dir"] < 0
out["F4_as_run"] = gain(F4)
out["cost_+1tick_each_side"] = gain(F4, 1)
out["cost_+2tick_each_side"] = gain(F4, 2)
out["deadband_share"] = {str(k): gain(lambda r, k=k: r["leg"] * r["dir"] < -k * r["legvol"]) for k in (0.0, 0.01, 0.02, 0.05, 0.10)}
out["deadband_contracts"] = {str(k): gain(lambda r, k=k: r["leg"] * r["dir"] < -k) for k in (0, 5, 25, 50, 100)}
sk = [r for r in rows if F4(r)]
out["leave_one_out"] = {f'{r["day"]} {r["member"]} {r["r"]:+.2f}R': gain(lambda q, r=r: F4(q) and q is not r) for r in sk}
out["variants_info_only"] = {
    "incl_sweep_bar": gain(lambda r: r["incl_sweep"] * r["dir"] < 0),
    "last_closed_bar_only": gain(lambda r: r["last_delta"] * r["dir"] < 0),
    "sweep_bar_delta_with_trade(=no absorption)": gain(lambda r: r["sweep_delta"] * r["dir"] > 0),
}
# exact permutation on R: all C(32,4) subsets
rr = np.array([r["r"] for r in rows]); obs = -rr[[F4(r) for r in rows]].sum()
cnt = tot = 0
for c in itertools.combinations(range(len(rr)), 4):
    tot += 1; cnt += (-rr[list(c)].sum()) >= obs - 1e-9
out["exact_perm_p_R"] = round(cnt / tot, 4)
out["n_trades"] = len(rows); out["dup_t_dir"] = len(rows) - len({(z["t"], z["dir"]) for z in A})
json.dump(out, open("/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/verify-of-filter/stress_real.json", "w"), indent=1)
print(json.dumps(out, indent=1))
