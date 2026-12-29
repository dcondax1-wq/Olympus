"""Checks on this lane's own code. python -X utf8 verify.py <a|b|c|d>"""
import csv, datetime as dt, zoneinfo
from core import *
from run_a import book, slide
import run_b as RB
w = sys.argv[1]
if w == 'a':                                                        # look-ahead: cut the data at 40 dates, today's signal must not change
    d = daily('NQ'); P, _ = book('NQ', d); bad = 0; rng = np.random.default_rng(1)
    for k in rng.integers(230, len(d) - 1, 40):
        x = d.iloc[:k + 1][['day', 'o', 'h', 'l', 'c', 'last', 'first']].reset_index(drop=True); full = bars('NQ'); n = int(d['last'].iat[k]) + 1
        import core; keep = dict(core._C); core._C.clear(); core._C['NQ'] = {q: v[:n] for q, v in full.items()}
        y = daily('NQ'); Q, _ = book('NQ', y); bad += any(Q[r][-1] != P[r][k] for r in P); core._C.clear(); core._C.update(keep)
    print('a) signals that change when later data is removed:', bad, 'of 40')
if w == 'b':                                                        # the fades against the repo harness, 1 micro, 1 tick each side
    for nm, sig in (('VWAP', RB.RV.s1_vwap('NQ')), ('ONHL', RB.RV.s5_onfade('NQ')), ('D80', pd.DataFrame(RB.AU.build('NQ', 'D80', .7, RB.AU.sessions('NQ'), 5.)))):
        s = sig.assign(qty=1.); h = H.simulate(s, 'NQ', eod_mod=955); f = price(RB.from_sig('NQ', s), 'NQ', ticks=(1, 1, 1))
        m = f.assign(entry_t=bars('NQ')['T'][f.i]).merge(h, on='entry_t'); x = (m.usd_x - m.usd_y).abs()
        print('b)', nm, 'mine', len(f), round(f.usd.sum()), 'harness', len(h), round(h.usd.sum()), 'same trade within $1:', f'{100 * (x < 1).mean():.1f}%')
if w == 'c':                                                        # IBS form M again from the raw csv, no pandas, no shared code
    Z = zoneinfo.ZoneInfo('America/New_York'); R = {}
    for r in csv.reader(open(os.path.join(ROOT, 'data', 'NQ_5m.csv'))):
        if r[0] == 'time': continue
        t = dt.datetime.fromtimestamp(int(r[0]), Z); day = (t + dt.timedelta(hours=6)).date(); R.setdefault(day, []).append((t.hour * 60 + t.minute, *map(float, r[1:5])))
    K = sorted(k for k in R if sum(570 <= b[0] < 960 for b in R[k]) >= 12 and any(b[0] == 570 for b in R[k])); tot = {}; n = 0
    for a, z in zip(K, K[1:]):
        q = [b for b in R[a] if 570 <= b[0] < 960]; hi, lo, c = max(b[2] for b in q), min(b[3] for b in q), q[-1][4]
        if hi > lo and (c - lo) / (hi - lo) < .2:
            e = R[z][0][1]; ex = next((b[1] for b in R[z] if 955 <= b[0] < 1080), None)
            if ex is None: ex = [b for b in R[z] if b[0] < 955 or b[0] >= 1080][-1][4]
            u = (ex - e - 1.25) * 2 - 1.9; n += 1; y = '2021-25' if z.year < 2026 else '2026H1' if z.month < 7 else '2026H2'; tot[y] = tot.get(y, 0) + u
    print('c) IBS recount:', n, {k: round(v) for k, v in tot.items()})
if w == 'd':                                                        # form H yardstick (extra, descriptive): held days against the same calendar slid to random dates
    d = daily('NQ'); P, cnt = book('NQ', d); u = np.diff(d.c.to_numpy()) * 2.; dd = d.day.to_numpy()[1:].astype('datetime64[D]')
    for k, v in {**P, 'ANY10': (cnt >= 1).astype(int)}.items():
        h = held('NQ', d, v); print('d)', k, 'trades', len(h), 'net', round(h.usd.sum()), 'worst open loss $', round(h.mae.min() * 2), '| $ per held day', slide(u, v[:-1], days_=dd))
    print('d) long every day close to close, one micro: $', round(u.sum()))
    FR = {nm: pd.read_csv(os.path.join(HERE, f'raw_{nm}.csv'), parse_dates=['day']) for nm in ('GAP', 'GAPH', 'VWAP', 'VWAPR', 'D80', 'ONHL', 'PDHL')}
    out = {nm: (evals(dayseries([f])), evals(dayseries([f], demean=True))) for nm, f in FR.items()}; print('d) Builder 50K, real / no edge', out)
    json.dump(out, open(os.path.join(HERE, 'results_fade_evals.json'), 'w'))
