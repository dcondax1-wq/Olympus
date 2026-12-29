"""Independent simulator for the book lane check (paper research). Written from the words only; see PLAN.md."""
import csv, functools, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..')); TICK = .25; END = '2026-12-22'
PV = {'NQ': 2., 'ES': 5.}; FILL = {'mid': (4, 2, 1, 0), 'worst': (8, 4, 1, 0)}       # ticks: entry, stop, time exit, target


@functools.lru_cache(None)
def load(sym='NQ', tf='5m'):
    b = pd.read_csv(os.path.join(ROOT, 'data', f'{sym}_{tf}.csv')); t = pd.to_datetime(b.time, unit='s', utc=True).dt.tz_convert('America/New_York')
    b['m'] = t.dt.hour * 60 + t.dt.minute; b['d'] = t.dt.strftime('%Y-%m-%d'); return b


@functools.lru_cache(None)
def sess(sym='NQ'):
    """Every cash session: date, bars; full = 78 bars."""
    b = load(sym); r = b[(b.m >= 570) & (b.m < 960) & (b.d <= END)]; S = []
    for d, g in r.groupby('d', sort=True):
        S.append(dict(d=d, full=len(g) == 78 and g.m.iloc[0] == 570, t=g.time.to_numpy(), O=g.open.to_numpy(float), H=g.high.to_numpy(float), L=g.low.to_numpy(float), C=g.close.to_numpy(float)))
    ro = json.load(open(os.path.join(ROOT, 'data', f'{sym}_rolls.json')))['rolls']; pc = None; R, T = [], []; Rf, Tf = [], []; prev = None; pcf = None
    for s in S:
        s['off'] = sum(x['gap'] for x in ro if int(x['switch_t']) > s['t'][0]); s['roll'] = any(x['switch_day'] == s['d'] for x in ro)
        s['pc'], s['pc_full'], s['after_half'] = pc, pcf, bool(prev is not None and not prev['full'])
        s['adr_f'], s['atr_f'] = (np.mean(Rf[-20:]) if len(Rf) >= 20 else None), (np.mean(Tf[-14:]) if len(Tf) >= 14 else None)
        s['adr_a'], s['atr_a'] = (np.mean(R[-20:]) if len(R) >= 20 else None), (np.mean(T[-14:]) if len(T) >= 14 else None)
        h, l = s['H'].max(), s['L'].min(); rg = h - l; tr = rg if pc is None else max(h, pc) - min(l, pc); R.append(rg); T.append(tr)
        if s['full']: Rf.append(rg); Tf.append(tr); pcf = s['C'][-1]
        pc = s['C'][-1]; prev = s
    return S


# CPI and jobs-report days missing from data/news/events.csv (it starts them in Oct 2023). From the BLS schedule pages bls.gov/schedule/2021, 2022, 2023 home.htm, read 2026-12-28.
BLS = set('''2021-10-13 2021-11-10 2021-12-10 2022-01-12 2022-02-10 2022-03-10 2022-04-12 2022-05-11 2022-06-10 2022-07-13 2022-08-10 2022-09-13 2022-10-13 2022-11-10 2022-12-13 2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13 2023-07-12 2023-08-10 2023-09-13
2021-10-08 2021-11-05 2021-12-03 2022-01-07 2022-02-04 2022-03-04 2022-04-01 2022-05-06 2022-06-03 2022-07-08 2022-08-05 2022-09-02 2022-10-07 2022-11-04 2022-12-02 2023-01-06 2023-02-03 2023-03-10 2023-04-07 2023-05-05 2023-06-02 2023-07-07 2023-08-04 2023-09-01'''.split())


@functools.lru_cache(None)
def news(kind='fed'):
    if kind == 'none': return set()
    if kind == 'full': return news('fed') | BLS
    E = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'news', 'events.csv'))))
    if kind == 'fed': return {e['date'] for e in E if e['impact'] == 'high' and any(w in e['event'] for w in ('FOMC rate decision', 'CPI (', 'Non-Farm Payrolls'))}
    return {e['date'] for e in E if e['impact'] == 'high'}


def signals(rule, sym='NQ', pc='pc', avg='f', cal='fed', cancel=False, gap=None, move=None, against=None, n=None, tgt=2., raw=False, tfrom='open'):
    """-> [(session index, entry bar, side, stop price, target multiple or None)]"""
    S = sess(sym); out = []
    for k, s in enumerate(S):
        if not s['full'] or s[pc] is None: continue
        O, Hh, L, C = s['O'], s['H'], s['L'], s['C']; adr, atr = s['adr_' + avg], s['atr_' + avg]; o = O[0]; g = o - s[pc]
        if raw: g -= (s['off'] - S[k - 1]['off'])                                      # the gap as the two contracts printed it
        if rule == 'O5':
            q = n or 6
            if atr is None or abs(g) < (.5 if gap is None else gap) * atr: continue
            x = C[q - 1] - o
            if x: out.append((k, q, 1 if x > 0 else -1, (L[:q].min() - TICK) if x > 0 else (Hh[:q].max() + TICK), None))
        elif rule == 'IBX':
            q = n or 12
            if adr is None or abs(g) < (.1 if gap is None else gap) * adr or s['d'] in news(cal) or g == 0: continue
            hi, lo = Hh[:q].max(), L[:q].min(); sd = 1 if g > 0 else -1
            for j in range(q, 66):                                                     # last deciding bar closes 15:00
                if (C[j] > hi) if sd > 0 else (C[j] < lo): out.append((k, j + 1, sd, (hi + lo) / 2, ('abs', C[j] + sd * tgt * abs(C[j] - (hi + lo) / 2)) if tfrom == 'close' and tgt else tgt)); break
                if cancel and ((C[j] < lo) if sd > 0 else (C[j] > hi)): break
        elif rule == 'OD':
            q = n or 3
            if adr is None: continue
            x = C[q - 1] - o; sd = 1 if x > 0 else -1; bad = (o - L[:q].min()) if sd > 0 else (Hh[:q].max() - o)
            if abs(x) >= (.1 if move is None else move) * adr and bad <= (.05 if against is None else against) * adr:
                out.append((k, q, sd, (L[:q].min() - TICK) if sd > 0 else (Hh[:q].max() + TICK), tgt))
    return out


def walk(s, j, sd, sdist, tm, mode='harsh', from_fill=0, tdist=None):
    """Entry at the open of bar j. sdist / tdist in points from that open. Returns exit bar, gross exit price, why, worst open points."""
    O, Hh, L = s['O'], s['H'], s['L']; e = O[j]; st = e - sd * sdist; tg = None if tm is None and tdist is None else e + sd * ((tdist if tdist is not None else tm * (sdist + from_fill)) + from_fill)
    w = 0.
    for i in range(j, 77):
        bad, good = (L[i], Hh[i]) if sd > 0 else (Hh[i], L[i])
        hs = (bad - st) * sd <= 0 and not (mode == 'noentry' and i == j); ht = tg is not None and (good - tg) * sd >= TICK
        if hs and ht and mode == 'friendly': hs = False
        if hs:
            px = st if i == j or (O[i] - st) * sd >= 0 else O[i]; return i, px, 'STOP', min(w, (px - e) * sd)
        w = min(w, (bad - e) * sd)
        if ht: return i, (tg if i == j or (O[i] - tg) * sd <= 0 else tg), 'TARGET', w
    return 77, O[77], 'TIME', w


def run(sig, sym='NQ', mode='harsh', fill='mid', late=0, from_fill=0, rule=''):
    S = sess(sym); ti, to, tx, tt = FILL[fill] if isinstance(fill, str) else fill; pv = PV[sym]; R = []
    for k, j, sd, st, tm in sig:
        s = S[k]; j0 = j; j += late
        if j >= 77: continue
        e = s['O'][j]; dist = (e - st) * sd
        if dist <= 0: continue
        td = (tm[1] - e) * sd if isinstance(tm, tuple) else None                       # target fixed at the signal, not at the entry
        if td is not None and td <= 0: continue
        x, px, why, w = walk(s, j, sd, dist, None if td is not None else tm, mode, from_fill, td)
        g = (px - e) * sd; u = (g - (ti + {'STOP': to, 'TIME': tx, 'TARGET': tt}[why]) * TICK) * pv - 1.9
        R.append((s['d'], rule, k, j, x, sd, e, px, dist, why, g, u, min(u, (w - ti * TICK) * pv - 1.9), s['t'][j], s['t'][x]))
    return pd.DataFrame(R, columns=['d', 'rule', 'k', 'j', 'x', 'side', 'entry', 'exit', 'dist', 'why', 'gross', 'usd', 'low', 't_in', 't_out'])


def noise():
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import div_search as V
    W = V.run_na(dict(fam='NA', vm=1.0, start=(10, 0), maxn=99, exit='trail', upd='check')); B = V.D(); S = sess(); ix = {s['d']: k for k, s in enumerate(S)}; R = []
    for w in W:
        d = B.days[w['k']]; sd = w['dir']; u = (w['pts'] - 3 * TICK - (TICK if w['exit'] == 'STOP' else 0)) * 2 - 1.9
        if d in ix: R.append((d, 'NOISE', ix[d], w['j'] + 1, w['exit_j'], sd, w['entry'] - sd * TICK, w['exit_px'] + sd * TICK, w['risk'], w['exit'], w['pts'] + 2 * TICK, u, min(u, w['mae'] * 2 - 3.4), S[ix[d]]['t'][w['j'] + 1], S[ix[d]]['t'][w['exit_j']]))
    return pd.DataFrame(R, columns=['d', 'rule', 'k', 'j', 'x', 'side', 'entry', 'exit', 'dist', 'why', 'gross', 'usd', 'low', 't_in', 't_out'])


def noise2(late=0, raw=False, sym='NQ', floor=10.):
    """Rule P recoded from the words of tools/div_search.py's header, own code: noise = average |move from the open| at that minute, last 14 full sessions, points."""
    S = [(k, s) for k, s in enumerate(sess(sym)) if s['full']]; b = load(sym); vol = dict(zip(b.time, b.volume)); hist = []; R = []; pcl = None; poff = 0
    for k, s in S:
        O, Hh, L, C = s['O'], s['H'], s['L'], s['C']; o = O[0]; v = np.array([vol[t] for t in s['t']], float); vw = np.cumsum((Hh + L + C) / 3 * v) / np.maximum(np.cumsum(v), 1.)
        pc = s['pc'] if s['pc'] is not None else None
        if raw and pc is not None: pc = pc + s['off'] - sess(sym)[k - 1]['off']
        mv = np.abs(C - o)
        if len(hist) >= 14 and pc is not None:
            sg = np.mean(hist[-14:], axis=0); up, dn = max(o, pc) + sg, min(o, pc) - sg; free = 5
            for j in range(5, 66, 6):
                if j < free: continue
                sd = 1 if C[j] > up[j] else -1 if C[j] < dn[j] else 0
                if not sd: continue
                lv = lambda i: max(up[i], vw[i]) if sd > 0 else min(dn[i], vw[i])
                j0 = j + 1 + late; e = O[j0]; en = e + sd * TICK; m = max(floor, .25 * sg[j]); stp = min(lv(j), en - m) if sd > 0 else max(lv(j), en + m); first = abs(en - stp)
                if (en - stp) * sd <= 0: continue
                x, px, why, w = 77, O[77], 'TIME', 0.
                for i in range(j0, 77):
                    bad = L[i] if sd > 0 else Hh[i]
                    if (bad - stp) * sd <= 0: x, px, why = i, (stp if (O[i] - stp) * sd >= 0 else O[i]), 'STOP'; w = min(w, (px - e) * sd); break
                    w = min(w, (bad - e) * sd)
                    if (i - 5) % 6 == 0 and (C[i] - lv(i)) * sd > 0 and (lv(i) - stp) * sd > 0: stp = lv(i)
                g = (px - e) * sd; u = (g - (4 + (2 if why == 'STOP' else 1)) * TICK) * PV[sym] - 1.9
                R.append((s['d'], 'NOISE', k, j0, x, sd, e, px, first, why, g, u, min(u, (w - 1.) * PV[sym] - 1.9), s['t'][j0], s['t'][x])); free = x + 1
        hist.append(mv)
    return pd.DataFrame(R, columns=['d', 'rule', 'k', 'j', 'x', 'side', 'entry', 'exit', 'dist', 'why', 'gross', 'usd', 'low', 't_in', 't_out'])


def book(frames):
    """One account, 1 MNQ a signal: a signal against anything still open is skipped. A stop or target hit inside the entry bar comes after its open, so that trade is still open."""
    f = pd.concat(frames).sort_values(['t_in', 'rule'], kind='stable').reset_index(drop=True); keep = []; op = []; skipped = 0
    for r in f.itertuples():
        op = [q for q in op if q[0] > r.t_in or (q[0] == r.t_in and q[2] != 'TIME')]
        if any(q[1] != r.side for q in op): skipped += 1; continue
        keep.append(r.Index); op.append((r.t_out, r.side, r.why))
    g = f.loc[keep].reset_index(drop=True); g.attrs['skipped'] = skipped; return g


SP = {'2022': ('2022', '2022~'), '2023': ('2023', '2023~'), '2024': ('2024', '2024~'), '2025': ('2025', '2025~'), '2021-25': ('2021', '2025~'), '26H1': ('2026-01', '2026-06~'), '26H2': ('2026-07', '2026~'), '2026': ('2026', '2026~'), 'all': ('2021', '2026~')}
def span(f, s): a, z = SP[s]; return f[(f.d >= a) & (f.d <= z)]
def st(f, s='all', sym='NQ'):
    x = span(f, s).usd.to_numpy(); a, z = SP[s]; nd = sum(a <= q['d'] <= z for q in sess(sym))
    if not len(x): return dict(n=0, net=0)
    c = np.cumsum(x); g = -x[x < 0].sum()
    return dict(n=len(x), wk=round(len(x) / nd * 5, 2), win=round(100 * (x > 0).mean()), pf=round(float(x[x > 0].sum() / g), 2) if g else None, net=round(float(x.sum())), mo=round(float(x.sum() / nd * 21)), dd=round(float((c - np.maximum.accumulate(np.r_[0, c])[1:]).min())), t=round(float(x.mean() / (x.std(ddof=1) / len(x) ** .5)), 2) if len(x) > 2 else None)
