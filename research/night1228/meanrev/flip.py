"""Addendum 2: own entry times, side flipped by a coin (needs run_b.py's raw_*.csv). python -X utf8 flip.py -> results_flip.json"""
from core import *
if __name__ == '__main__':
    out = {}; rng = np.random.default_rng(5)
    for nm in ('GAP', 'GAPH', 'VWAP', 'VWAPR', 'D80', 'ONHL', 'PDHL'):
        f = pd.read_csv(os.path.join(HERE, f'raw_{nm}.csv'), parse_dates=['day']); W, X = [], []
        for w in f.itertuples():
            s = -w.side; W.append(walk('NQ', w.i, w.side, w.entry - w.side * w.sd, w.entry + w.side * w.td)); X.append(walk('NQ', w.i, s, w.entry - s * w.sd, w.entry + s * w.td))
        a, b = price(W, 'NQ'), price(X, 'NQ'); assert abs(a.usd.sum() - f.usd.sum()) < 1 and len(a) == len(b) and (a.i.values == b.i.values).all()
        r = {}
        for sp, m in (('2021-25', (f.day < '2026-01-01').to_numpy()), ('2026', (f.day >= '2026-01-01').to_numpy()), ('all', np.ones(len(f), bool))):
            u, v = a.usd.to_numpy()[m], b.usd.to_numpy()[m]; c = rng.random((5000, len(u))) < .5; z = np.where(c, u, v).sum(1)
            r[sp] = dict(rule=round(u.sum()), other_side=round(v.sum()), coin=round(z.mean()), p=round((1 + int((z >= u.sum()).sum())) / 5001, 3))
        out[nm] = r; print(nm, r)
    json.dump(out, open(os.path.join(HERE, 'results_flip.json'), 'w'), indent=0)
