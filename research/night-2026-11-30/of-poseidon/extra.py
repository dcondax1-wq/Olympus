"""POST-HOC, descriptive only (written after the pre-registered run): decompose V3 ABSX into its 4R cap and its absorption exit,
and show why V1 almost never confirms. Not tested, not in Holm, cannot change a verdict."""
import json, numpy as np
import poseidon_lane as X
days, sigs, Dy, Pth, B = X.tick_days()
absd = [s for s in sigs if s['absorbed']]
ratios = []
for s in absd:
    bars = Dy[s['day']].bars; i = Dy[s['day']].row_of_t.get(s['t_sig'])
    for k in (i + 1, i + 2):
        ratios.append(float(bars.delta.iat[k]) * s['d'] / float(bars.volume.iat[k]))
allr = []
for d in days:
    b = Dy[d].bars; r = b[(b['mod'] >= 570) & (b['mod'] < 960)]
    allr += list((r.delta / r.volume).abs())
out = {"v1_flip_ratio_quantiles": {q: round(float(np.quantile(ratios, q)), 3) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)},
       "rth_abs_delta_share_quantiles": {q: round(float(np.quantile(allr, q)), 3) for q in (0.5, 0.75, 0.9, 0.95)}}
b0 = [s for s in sigs if s['taken']]
rows = {"T4R_only": [], "ABSX_2R": []}
for s in b0:
    f = X.ST.entry_e5(s, Pth[s['day']])
    if f is None: continue
    P, d = Pth[s['day']], s['d']; px = f[0]; risk = (px - s['stop']) * d
    rows["T4R_only"].append({**X.finish(X.walk_x(s, f, P, px + d * 4 * risk)), "day": s['day']})
    bars = Dy[s['day']].bars; t5 = int(P.t[f[1]]) // 300 * 300; xs = []
    for k in range(len(bars)):
        t = int(bars.t.iat[k])
        if t <= t5 or bars['mod'].iat[k] > 950: continue
        if (float(bars.close.iat[k]) - px) * d >= 0.5 * risk and X.absorbed_against(Dy[s['day']], t, -d):
            xs.append(t + 300)
    rows["ABSX_2R"].append({**X.finish(X.walk_x(s, f, P, px + d * 2 * risk, exit_events=xs[:1])), "day": s['day']})
A = [d for d in days if d < X.SPLIT_B]; Bd = [d for d in days if d >= X.SPLIT_B]
for k, T in rows.items():
    out[k] = {"all": X.stats(T, days), "A": X.stats([r for r in T if r['day'] < X.SPLIT_B], A),
              "B": X.stats([r for r in T if r['day'] >= X.SPLIT_B], Bd)}
json.dump(out, open('results_posthoc.json', 'w'), indent=1)
print(json.dumps({k: (v if not isinstance(v, dict) or 'all' not in v else {h: {x: v[h].get(x) for x in ('n','mean_R','pf','net_250','mo_250','dd_250','net_1')} for h in ('all','A','B')}) for k, v in out.items()}, indent=1))

# post-hoc 2: does a wider fixed target help the bar twin (level fade WITHOUT absorption) in history?
tdays, TT = X.twin(X.HTF(), extra=(3.0, 4.0))
tw = {}
for sp, (a, b) in X.SPANS.items():
    sd = [d for d in tdays if a <= d <= b]
    tw[sp] = {k: X.stats([r for r in TT[k] if a <= r['day'] <= b], sd) for k in ("B0", "T3R", "T4R")}
    for k in ("T3R", "T4R"):
        tw[sp][k]["p_vs_B0"] = X.signflip([r for r in TT["B0"] if a <= r['day'] <= b], [r for r in TT[k] if a <= r['day'] <= b], sd)
out["twin_fixed_targets_posthoc"] = tw
json.dump(out, open('results_posthoc.json', 'w'), indent=1)
for sp in tw:
    print(sp, {k: (tw[sp][k]['mean_R'], tw[sp][k]['pf'], tw[sp][k]['mo_250'], tw[sp][k].get('p_vs_B0')) for k in tw[sp]})
