"""AI desk, paper only. `quote BATCH` = read real prices for locked forecasts and write the paper bets; `settle BATCH` = results. Rules: PREREG.md."""
import sys, json, os, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'kalshi27-combos'))
import kget
kget.GAP = 0.6
HERE = os.path.dirname(os.path.abspath(__file__)); fee = lambda p: 0.07 * p * (1 - p)
f = lambda m, k: float(m.get(k) or 0)
def load(b, n): return json.load(open(f'{HERE}/{b}/{n}.json'))
def quote(b):
    if os.path.exists(f'{HERE}/{b}/bets.json'): sys.exit('already quoted: prices are read once')
    Q, A, B = load(b, 'questions'), load(b, 'a'), load(b, 'b'); out = []; now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    for q, x, y in zip(Q, A, B):
        assert q['ticker'] == x['ticker'] == y['ticker']
        m = kget.get('/markets/' + q['ticker']).get('market') or {}
        bid, ask = f(m, 'yes_bid_dollars'), f(m, 'yes_ask_dollars'); mid = (bid + ask) / 2; p = (x['p'] + y['p']) / 2; half = (p + mid) / 2
        r = dict(n=q['n'], ticker=q['ticker'], q=q['question'], yes=q['yes_means'], a=x['p'], b=y['p'], claude=round(p, 4), bid=bid, ask=ask, mid=round(mid, 4), half=round(half, 4), at=now, status=m.get('status'))
        if x.get('saw_odds') or y.get('saw_odds'): r['out'] = 'saw odds'
        elif not (0 < bid < ask < 1): r['out'] = 'no two-sided price'
        elif abs(x['p'] - y['p']) > .25: r['nobet'] = 'readers disagree'
        else:
            ey, en = half - ask - fee(ask), (1 - half) - (1 - bid) - fee(1 - bid)
            if max(ey, en) >= .03:
                yes = ey >= en; c = ask if yes else 1 - bid; k = int(2.5 / c)
                r['bet'] = dict(side='YES' if yes else 'NO', price=round(c, 4), n=k, cost=round(k * c, 2), fee=round(k * fee(c) + .00499, 2), edge=round(max(ey, en), 3))
        out.append(r)
    json.dump(out, open(f'{HERE}/{b}/bets.json', 'w'), indent=1)
    for r in out: print(r['n'], r['q'][:58], '|', r['yes'][:16], '| A', r['a'], 'B', r['b'], '| price', r['bid'], r['ask'], '|', r.get('out') or r.get('nobet') or r.get('bet') or '-')
def settle(b):
    R = load(b, 'bets'); s = []
    for r in R:
        if 'result' not in r:
            m = kget.get('/markets/' + r['ticker']).get('market') or {}
            if m.get('result') in ('yes', 'no'): r['result'] = m['result']
        if 'result' in r and 'out' not in r:
            y = r['result'] == 'yes'; s.append(((r['claude'] - y) ** 2, (r['half'] - y) ** 2, (r['mid'] - y) ** 2)); t = r.get('bet')
            if t and not t.get('cancelled'): t['pnl'] = round((t['n'] if (t['side'] == 'YES') == y else 0) - t['cost'] - t['fee'], 2)
    json.dump(R, open(f'{HERE}/{b}/bets.json', 'w'), indent=1); n = len(s); B = [r['bet'] for r in R if 'pnl' in r.get('bet', {})]
    print(b, 'settled', n, 'Brier claude/half/price', *[round(sum(x[i] for x in s) / n, 4) for i in range(3)] if n else '', '| bets', len(B), 'paper $', round(sum(x['pnl'] for x in B), 2))
if __name__ == '__main__': dict(quote=quote, settle=settle)[sys.argv[1]](sys.argv[2])
