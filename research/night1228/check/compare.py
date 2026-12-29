"""Step 2: trade by trade against the book lane's stored trades. Learned from its code only after mine had run."""
from sim import *
import io, subprocess
BOOK = '31bb1bcc'                                                                      # the book lane's commit that was checked
P = sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else None              # optional folder with its two csv files; else read from git (branch night-1228-book must be fetched)
def theirs(f):
    x = pd.read_csv(os.path.join(P, f) if P else io.StringIO(subprocess.run(['git', 'show', f'{BOOK}:research/night1228/book/{f}'], cwd=ROOT, capture_output=True, text=True, check=True).stdout)); x['sd'] = np.where(x.side == 'long', 1, -1); x['tin'] = x.time_in_et; x['d'] = x.time_in_et.str[:10]; x['usd'] = x.usd_1mnq; return x
et = lambda t: pd.to_datetime(t, unit='s', utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d %H:%M')
KW = dict(O5=dict(avg='a'), IBX=dict(avg='a', cal='high', tfrom='close'), OD=dict(avg='a'))       # the book lane's readings, learned from its code
def cmp(mine, th, show=0):
    a = mine.assign(tin=et(mine.t_in)); m = a.merge(th, on=['rule', 'tin'], how='outer', suffixes=('', '_t'), indicator=True); b = m[m._merge == 'both']
    same = b[(b.side == b.sd)]; dif = (same.usd - same.usd_t).abs()
    r = dict(mine=len(a), theirs=len(th), matched=len(same), same_dollar=int((dif < .06).sum()), only_mine=int((m._merge == 'left_only').sum()), only_theirs=int((m._merge == 'right_only').sum()), net_mine=round(a.usd.sum()), net_theirs=round(th.usd.sum()))
    if show: print(same[dif >= .06][['rule', 'tin', 'why', 'exit_t' if 'exit_t' in same else 'exit', 'usd', 'usd_t']].head(show).to_string()); print(m[m._merge != 'both'][['rule', 'tin', 'usd', 'usd_t', '_merge']].head(show).to_string())
    return r
if __name__ == '__main__':
    TA, TB = theirs('trades_B3.csv'), theirs('trades_N3.csv'); out = {}
    for r in ('O5', 'IBX', 'OD'):
        th = TA[TA.rule == r]; base = dict(); print('\n' + r, 'theirs by span', {s: round(span(th, s).usd.sum()) for s in SP})
        rows = [('my main reading', {})] + [(k, {k: v}) for k, v in KW[r].items()] + [('all their readings', KW[r])]
        for nm, kw in rows: f = run(signals(r, **kw), rule=r); out[f'{r} {nm}'] = cmp(f, th, 6 if nm == 'all their readings' else 0); print(f'  {nm:20}', out[f'{r} {nm}'], {s: round(span(f, s).usd.sum()) for s in ('2021-25', '26H1', '26H2')})
    N2 = noise2(); print('\nNOISE, my own code against noise27:', cmp(N2, TB[TB.rule == 'NOISE'], 5), 'all', round(N2.usd.sum()), 'noise27 all', round(noise().usd.sum()), len(N2), len(noise()))
    full = {r: run(signals(r, **KW[r]), rule=r) for r in KW}; N = noise()
    for nm, fr, th in (('BOOK A', [full['O5'], full['IBX'], full['OD']], TA), ('BOOK B', [full['O5'], full['IBX'], N], TB)):
        b = book(fr); out[nm] = cmp(b, th, 5); print('\n' + nm, 'skipped', b.attrs['skipped'], out[nm])
    json.dump(out, open(os.path.join(HERE, 'compare.json'), 'w'), indent=1)
