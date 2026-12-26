"""python -X utf8 research/wave26/s-btc/cheap.py -> cheap.json (PREREG addendum C). Runs itself once per fee; about a minute."""
import subprocess, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import *


def one():
    sys.path.insert(0, SW); import importlib.util as iu
    sp = iu.spec_from_file_location("swing_run", os.path.join(SW, "run.py")); sw = iu.module_from_spec(sp); sp.loader.exec_module(sw); sw.COST = FEE
    res = {}
    for coin in START:
        with ProcessPoolExecutor(3) as ex: S = np.stack(list(ex.map(shifts, [(coin, r, j) for r, j in VAR])))
        nul = S[:, 0, 1:]; mu, sd = nul.mean(1), nul.std(1); best = ((nul - mu[:, None]) / sd[:, None]).max(0)
        day, b4, grid, r = market(coin); hw = np.ones(len(r)); hw[0] = 0; z = np.zeros(len(r)); m2 = grid >= MID; o = res[coin] = {"hold_tax": [round(sw.after_tax(np.ones(k.sum()), r[k], z[k], grid[k]), 2) for k in (np.ones(len(r), bool), m2)]}
        for ru in ("A2", "F2"):
            v = VAR.index((ru, 0)); w = weights(ru, 0, day, b4, grid)
            o[ru] = {"x": [round(float(np.prod(1 + growth(w, r)[k])), 2) for k in (~m2, m2)], "hold": [round(float(np.prod(1 + growth(hw, r)[k])), 2) for k in (~m2, m2)],
                     "fw_money": round(float((1 + (best >= (S[v, 0, 0] - mu[v]) / sd[v]).sum()) / (NS + 1)), 4), "tax": [round(sw.after_tax(w[k], r[k], z[k], grid[k]), 2) for k in (np.ones(len(r), bool), m2)]}
        # ETF hours: the state wanted at the last daily close, filled at 15:00 UTC on weekdays only
        h = load(coin); px = pd.Series(h.close.to_numpy(), index=h.index + pd.Timedelta(hours=1)); t = pd.date_range(START[coin], grid[-1], freq="D"); t = t[t.weekday < 5] + pd.Timedelta(hours=15)
        q = px.reindex(t, method="ffill").to_numpy(); rr = np.r_[0, q[1:] / q[:-1] - 1]; s = state("A2", 0, day, b4).reindex(t, method="ffill").to_numpy(); w = np.r_[0, s[:-1]]; hh = np.r_[0, np.ones(len(t) - 1)]; k2 = t >= MID
        o["A2_etf_hours"] = {"x": [round(float(np.prod(1 + growth(w, rr)[k])), 2) for k in (~k2, k2)], "hold": [round(float(np.prod(1 + growth(hh, rr)[k])), 2) for k in (~k2, k2)]}
    print(json.dumps(res))


if __name__ == "__main__":
    if len(sys.argv) > 1: one(); sys.exit()
    out = {}
    for fee in ("0.0085", "0.0045", "0.001"):
        out[fee] = json.loads(subprocess.run([sys.executable, "-X", "utf8", __file__, "one"], env={**os.environ, "BTC_FEE": fee, "OMP_NUM_THREADS": "1"}, capture_output=True, text=True, check=True).stdout.splitlines()[-1])
        for c, v in out[fee].items(): print(fee, c, v, flush=True)
    json.dump(out, open(os.path.join(HERE, "cheap.json"), "w"), indent=1)
