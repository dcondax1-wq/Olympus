"""atlas-shield POST-HOC comparisons (labelled; NOT pre-registered, never counted by the gates):
(1) ATLAS fully off on SW1-on days vs the shield on those days; (2) the shield vs random skips WITHIN SW1-on days.
    python -X utf8 research/wave1211/atlas-shield/posthoc.py  -> posthoc.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shield as S  # noqa: E402

def main():
    TV, sess, _ = S.R2.atlas_trades(lambda s: None)
    rows = S.R4.base_rows(TV)
    out = {}
    adx, v09 = S.flags()
    for c, v in {"backtest": (S.AR.ENTRY_X / S.TICK, S.AR.EXIT_X / S.TICK), "measured": (4.9, 1.0)}.items():
        P = S.R4.priced(rows, *v)
        for z, r in zip(P, [r for r in rows if r["q"] > 0]):
            z["entry_t"] = r["entry_t"]
        if c == "backtest":
            F = {(z["m"], z["entry_t"]): S.rule_flags(z["m"], z["entry_t"], adx, v09) for z in P}
            d, cl = S.vix_prev(); ST = S.switch_states(P, sess, d, cl)
        rng = np.random.default_rng(7)
        out[c] = {}
        for p in ("2026H1", "2026H2", "2021-25") + S.YEARS:
            a, b = S.PERIODS[p]
            on = [z for z in P if a <= z["day"] <= b and ST.get(z["day"], {}).get("SW1")]
            sh = [z for z in on if F[(z["m"], z["entry_t"])]["SH"]]
            pn = np.array([z["pnl"] for z in on])
            k = len(sh)
            rnd = (-pn[rng.random((2000, len(pn))).argsort(axis=1)[:, :k]].sum(axis=1)) if k and len(pn) else np.zeros(1)
            sv = -sum(z["pnl"] for z in sh)
            out[c][p] = {"on_day_trades": len(on), "on_day_net": round(float(pn.sum())) if len(pn) else 0,
                         "ATLAS_off_saves": round(-float(pn.sum())) if len(pn) else 0, "shield_saves": round(sv),
                         "shield_skips": k, "random_same_count_saves": round(float(rnd.mean())),
                         "p_shield_vs_random_in_on_days": round((float((rnd >= sv).sum()) + 1) / (len(rnd) + 1), 4)}
    json.dump(out, open(os.path.join(HERE, "posthoc.json"), "w"), indent=1)
    for c in out:
        for p, r in out[c].items():
            print(c, p, r)
main()
