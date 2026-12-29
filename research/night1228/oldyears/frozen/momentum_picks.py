"""The two leads and the reference rules: trades as CSV, luck adjustment, Monday split -> picks.json"""
from follow import *
from statistics import NormalDist
ET = "America/New_York"
def day20(mk, **k):
    """DAY20: 1h bars, buy/sell stop one tick beyond the 20-bar high/low, only entries 09:30-15:55, stop 2 x ATR(20), out on the opposite 10-bar extreme or 15:55; the system's signal after a winner is skipped"""
    t = RULES["T20"](mk, **k); q = mk.mod[t["i"].to_numpy(np.int64)]; return t[(q >= 570) & (q < 955)].reset_index(drop=True)
def monday(mk): return clocked(mk, 1080, 955, np.where(mk.days.dayofweek == 0, 1.0, 0.0))
def csv(t, name):
    i, j = t["i"].to_numpy(np.int64), t["j"].to_numpy(np.int64); f = lambda k: pd.to_datetime(m.T[k], unit="s", utc=True).tz_convert(ET).strftime("%Y-%m-%d %H:%M")
    pd.DataFrame(dict(time_in=f(i), time_out=f(j), side=np.where(t["side"] == 1, "long", "short"), price_in=t["in"].round(2), price_out=t["out"].round(2), exit=t["kind"].map({1: "stop", 2: "signal", 3: "15:55"}), usd_mid=usd(m, t).round(2), usd_worst=usd(m, t, WORST).round(2))).to_csv(os.path.join(HERE, f"trades_{name}.csv"), index=False)


if __name__ == "__main__":
    F = {}; N = noise(); L = {"DAY20": day20(m), "MONDAY": monday(m), "T20": RULES["T20"](m), "MA": RULES["MA"](m), "noise": N}
    for n in ("DAY20", "MONDAY", "MA"): csv(L[n], n)
    for n, t in L.items():
        p = usd(m, t); c = pd.Series(daily(t, p), m.days); c = c[c.index >= m.days[m.day[int(t["i"].min())]]]; F[n] = dict(sharpe=round(float(c.mean() / c.std() * 252 ** .5), 2), t_trades=round(float(p.mean() / p.std(ddof=1) * len(p) ** .5), 2), avg=round(float(p.mean()), 1), sd=round(float(p.std())), luck_adjusted={str(k): round(float(H.deflated_sharpe(c, k)["dsr"] if isinstance(H.deflated_sharpe(c, k), dict) else H.deflated_sharpe(c, k)), 2) for k in (1, 23, 500)})
        print(n, F[n])
    A = RULES["LONG"](m); pl = usd(m, A); dt = m.days[m.day[A["i"].to_numpy(np.int64)]]; w, y = dt.dayofweek.to_numpy(), dt.year.to_numpy(); ok = w < 5; rng = np.random.default_rng(5); F["monday_luck"] = {}
    for nm, q in (("2021-25", ok & (y < 2026)), ("2026", ok & (y == 2026))):
        x, ww = pl[q], w[q]; av = lambda z: np.array([x[z == k].mean() for k in range(5)]); real = av(ww); D = np.array([av(rng.permutation(ww)) for _ in range(5000)])
        F["monday_luck"][nm] = dict(avg_by_weekday=[round(float(v)) for v in real], best_of_five_p=round(float((D.max(1) >= real[0]).mean()), 3), monday_alone_p=round(float((D[:, 0] >= real[0]).mean()), 3))
    f = pd.Series(usd(m, L["MONDAY"]), m.days[m.day[L["MONDAY"]["i"].to_numpy(np.int64)]]); F["monday_after_the_first_look_2026_11_22"] = {str(k.date()): round(v) for k, v in f["2026-11-23":].items()}; F["monday_worst"] = {str(k.date()): round(v) for k, v in f.sort_values().head(5).items()}; F["monday_worst_open_loss"] = round(float((L["MONDAY"]["worst"] * 2).min()))
    b = pd.concat([N, L["DAY20"], L["MONDAY"]]).sort_values("i", kind="stable").reset_index(drop=True); mo = pd.Series(daily(b, usd(m, b)), m.days).groupby(m.days.to_period("M")).sum(); F["noise_day20_monday"] = dict(summary(b), eval=evals(b), losing_months=f"{int((mo < 0).sum())} of {len(mo)}")
    for k in ("monday_luck", "monday_after_the_first_look_2026_11_22", "monday_worst", "monday_worst_open_loss", "noise_day20_monday"): print(k, F[k])
    json.dump(F, open(os.path.join(HERE, "picks.json"), "w"), indent=1, default=float)
