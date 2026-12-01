"""Post-hoc checks (pre-registered in DESIGN.md, NOT used to pick): every variant on every split, +1 tick each side,
2x risk, and the portfolio 'adds' test with the spec scaled to the books' $250 risk. Writes results.json."""
import glob, json, os, sys
import numpy as np
REPO = '/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night'
LANE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, 'tools', 'factory')); sys.path.insert(0, REPO); os.chdir(REPO)
import core as K, books as BK  # noqa: E402

books = BK.load()
out = {}
for path in sorted(glob.glob(os.path.join(LANE, 'specs', 'f1_*.py'))):
    mod, D = K.load_spec(path)
    ctxs = K.contexts(D['symbol'], D['tf'])
    dates = {sp: K.split_dates(ctxs, sp) for sp in ('PICK', 'CHECK', 'REF')}
    card = json.load(open(os.path.join(LANE, 'cards', D['name'], 'card.json')))
    picked = card['picked']
    rows = []

    def summ(T):
        r = {}
        for sp, ds in dates.items():
            s = K.stats(T, ds)
            e = K.evals(T, ds)
            r[sp] = {k: s[k] for k in ('trades', 'per_week', 'pf', 'net', 'per_month', 'max_dd', 'win_pct')}
            r[sp]['pass50K'] = (e.get('50K') or {}).get('pass_pct')
            r[sp]['med50K'] = (e.get('50K') or {}).get('median_sessions_to_pass')
            r[sp]['pass25K'] = (e.get('25K') or {}).get('pass_pct')
        return r
    for vi, p in enumerate(D['variants']):
        rr = K.run_variant(mod, D, p, ctxs, check_lookahead=False)
        rows.append({'variant': vi, 'params': p, 'picked': vi == picked, 'counts': rr['counts'], **summ(rr['trades'])})
    p = D['variants'][picked]
    # +1 tick each side
    D2 = dict(D, entry_slip_ticks=D['entry_slip_ticks'] + 1)
    old = K.STOP_SLIP_TICKS
    K.STOP_SLIP_TICKS = old + 1
    cost1 = summ(K.run_variant(mod, D2, p, ctxs, check_lookahead=False)['trades'])
    K.STOP_SLIP_TICKS = old
    # 2x risk
    D3 = dict(D, risk_usd=D['risk_usd'] * 2)
    r3 = K.run_variant(mod, D3, p, ctxs, check_lookahead=False)
    risk2 = summ(r3['trades']); risk2_counts = r3['counts']
    # portfolio with the spec scaled to the books' risk
    T = K.run_variant(mod, D, p, ctxs, check_lookahead=False)['trades']
    scaled = {}
    for f in (0.25, 0.5):
        Ts = [dict(t, usd=t['usd'] * f * 250 / 250 * (250 / D['risk_usd']) / f * f, mae_usd=t['mae_usd'] * 250 / D['risk_usd'] * f / f) for t in T]
        # f is applied on top of the books-equal scale: spec $ x (250 / risk) x (f / 0.25)
        Ts = [dict(t, usd=t['usd'] * (250 / D['risk_usd']) * (f / 0.25), mae_usd=t['mae_usd'] * (250 / D['risk_usd']) * (f / 0.25)) for t in T]
        pf_ = K.portfolio(Ts, books, [c[0] for c in ctxs])
        scaled[f'books_x{f / 0.25:g}'] = {'adds': pf_.get('adds'), 'splits': {k: {kk: v[kk] for kk in ('sharpe_base', 'sharpe_with', 'net_over_dd_base', 'net_over_dd_with', 'adds')} for k, v in pf_.get('splits', {}).items()}}
    # by side / year for the picked variant
    by = {}
    for t in T:
        y = t['date'][:4]
        side = 'L' if t['dir'] == 1 else 'S'
        b = by.setdefault(y, {'L': [0, 0.0], 'S': [0, 0.0]})
        b[side][0] += 1; b[side][1] = round(b[side][1] + t['usd'], 2)
    out[D['name']] = {'picked': picked, 'params': p, 'risk_usd': D['risk_usd'], 'variants': rows, 'plus1tick': cost1,
                      'risk_x2': risk2, 'risk_x2_counts': risk2_counts, 'portfolio_scaled': scaled, 'by_year_side': by,
                      'factory': {k: card[k] for k in ('verdict', 'why', 'holm_p', 'placebo', 'counts')}}
json.dump(out, open(os.path.join(LANE, 'results.json'), 'w'), indent=1, default=str)
for n, o in out.items():
    print('==', n, 'risk', o['risk_usd'], 'picked', o['picked'], o['params'])
    for r in o['variants']:
        print('  v%d%s %-40s' % (r['variant'], '*' if r['picked'] else ' ', json.dumps(r['params'])),
              ' | '.join(f"{sp} n{r[sp]['trades']} {r[sp]['per_week']}/wk PF {r[sp]['pf']} ${r[sp]['net']:,.0f} ${r[sp]['per_month']:,.0f}/mo DD {r[sp]['max_dd']:,.0f} 50K {r[sp]['pass50K']}%" for sp in ('PICK', 'CHECK', 'REF')))
    for lab in ('plus1tick', 'risk_x2'):
        x = o[lab]
        print('  ', lab, ' | '.join(f"{sp} PF {x[sp]['pf']} ${x[sp]['net']:,.0f} ${x[sp]['per_month']:,.0f}/mo DD {x[sp]['max_dd']:,.0f} 50K {x[sp]['pass50K']}%" for sp in x))
    print('   risk_x2 counts', o['risk_x2_counts'])
    print('   portfolio scaled', json.dumps(o['portfolio_scaled']))
    print('   by year/side', json.dumps(o['by_year_side']))
