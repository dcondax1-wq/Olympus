"""Account-count money math for copy-trading ONE signal (ATLAS) across N MFFU accounts.

Research only (lane d-business, night 12-23). Reads research/anatomy/trades_atlas.json (1,288 ATLAS trades, R per trade,
2021-10 .. 2026-10). All accounts trade the SAME resampled path (copy trading = correlation 1). MFFU rules from
research/lit/mffu_rules.json / docs/ACCOUNT_RULES.md; owner prices. Simplifications (stated in RESULT.md): fixed % of room
sizing, a trade's loss is its R x risk (no worse open excursion than the stop), no inactivity, no news ban, no taxes.
Run: python research/discretion/d-business/sim.py  -> results.json next to it.
"""
import collections, datetime, json, os, random, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

PLANS = {  # MFFU-from-$0 units
    'B25': dict(price=63.0, target=1500, mll=1000, lock=100, cap=250, kind='builder', buffer=1100, pmin=250, pmax=1000,
                split=0.8, days=2, cons=0.5, min_days=1),
    'B50': dict(price=91.80, target=3000, mll=2000, lock=100, cap=500, kind='builder', buffer=2100, pmin=500, pmax=2000,
                split=0.8, days=2, cons=0.5, min_days=1),
    'R25': dict(price=97.20, target=1500, mll=1000, lock=100, cap=250, kind='rapid', buffer=1100, pmin=500, pmax=None,
                split=0.9, days=0, cons=None, min_days=4, eval_cons=0.30, cushion=500, since=250),
}
SEAT_ORDER = ['B25', 'B25', 'B50', 'R25', 'R25']
CAPS = {'B25': 2, 'B50': 1, 'R25': 3}
ROOM_F = 0.4
MIN_RISK = 80.0  # owner yes: ATLAS 1 micro under $100 room; ATLAS median stop ~40 NQ pts = $80 on 1 MNQ


def load_days():
    d = json.load(open(os.path.join(ROOT, 'research/anatomy/trades_atlas.json')))
    I = {k: i for i, k in enumerate(d['cols'])}
    spans = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in d['rows']:
        spans[r[I['span']]][r[I['day']]].append(r[I['r']])
    out = {}
    for sp, days in spans.items():
        ks = sorted(days)
        d0, d1 = datetime.date.fromisoformat(ks[0]), datetime.date.fromisoformat(ks[-1])
        wkd = sum(1 for i in range((d1 - d0).days + 1) if (d0 + datetime.timedelta(i)).weekday() < 5)
        sessions = int(wkd * 243 / 261)  # ~9 CME holidays a year
        recs = [days[k] for k in ks] + [[] for _ in range(max(0, sessions - len(ks)))]
        out[sp] = recs
    return out


def shifted(recs, edge):
    rs = [x for d in recs for x in d]
    delta = edge - st.mean(rs)
    return [[x + delta for x in d] for d in recs]


class Acct:
    def __init__(self, plan, stage='eval', profit=0.0, floor=None, fresh_cost=True):
        self.p = PLANS[plan]; self.plan = plan; self.stage = stage
        self.profit = profit; self.floor = -self.p['mll'] if floor is None else floor
        self.dead = False; self.days = 0; self.best = 0.0; self.cyc_days = 0; self.cyc_profit = 0.0; self.cyc_best = 0.0
        self.payouts = 0; self.since = 0.0; self.waiting = False; self.funded_sessions = 0

    def risk(self):
        room = self.profit - self.floor
        cap = self.p['cap'] if self.stage == 'eval' else self.p['cap']
        return max(MIN_RISK, min(cap, ROOM_F * room))  # 1 MNQ is the smallest size: ~40 pts x $2 = ~$80 at ATLAS's median stop

    def to_funded(self):
        self.stage = 'funded'; self.profit = 0.0; self.floor = -self.p['mll']; self.days = 0
        self.cyc_days = 0; self.cyc_profit = 0.0; self.cyc_best = 0.0; self.funded_sessions = 0; self.since = 0.0


def run_path(path, accts_init, rebuy=True, strict_one_builder=False):
    accts = [Acct(**a) for a in accts_init]
    fees = sum(PLANS[a['plan']]['price'] for a in accts_init if a.get('fresh_cost', True))
    paid = 0.0; first_pay = None; dead_n = 0; all_dead_at = None; dead_ever = set()
    for s, day in enumerate(path):
        for a in accts:
            if a.dead or a.waiting:
                continue
            dp = 0.0
            for R in day:
                rk = a.risk()
                if rk <= 0:
                    break
                dp += R * rk
                if a.profit + dp <= a.floor:  # intraday: open loss through the floor fails it
                    a.dead = True
                    break
            a.profit += dp
            if day and a.risk() >= 0:
                a.days += 1 if day else 0
            if a.dead:
                continue
            # EOD trail
            a.floor = min(max(a.floor, a.profit - a.p['mll']), a.p['lock'])
            if a.stage == 'eval':
                if day:
                    a.best = max(a.best, dp)
                ec = a.p.get('eval_cons')
                if a.profit >= a.p['target'] and a.days >= a.p['min_days'] and (ec is None or a.best <= ec * a.profit):
                    a.waiting = True  # passed: waits for a funded seat
            else:
                a.funded_sessions += 1
                if day:
                    a.cyc_days += 1; a.cyc_profit += dp; a.cyc_best = max(a.cyc_best, dp); a.since += dp
                p = a.p
                if p['kind'] == 'builder':
                    target_req = p['pmin'] if a.payouts == 0 else p['pmax']  # owner plan: first at the minimum, then the max
                    ok = (a.profit >= p['buffer'] + target_req and a.funded_sessions >= 2 and a.cyc_days >= p['days']
                          and a.cyc_profit > 0 and a.cyc_best <= p['cons'] * a.cyc_profit
                          and (a.payouts == 0 or a.since >= p['pmin']))
                    if ok:
                        req = target_req
                        a.profit -= req; paid += req * p['split']; a.payouts += 1; a.since = 0.0
                        a.cyc_days = 0; a.cyc_profit = 0.0; a.cyc_best = 0.0
                        first_pay = s if first_pay is None else first_pay
                        if a.payouts >= 4:  # owner plan: stop after payout 4 (5th = live, every sim sleeps)
                            a.dead = 'retired'
                else:
                    avail = a.profit - p['buffer'] - p['cushion']
                    if a.funded_sessions >= 2 and avail >= p['pmin'] and (a.payouts == 0 or a.since >= p['since']):
                        a.profit -= avail; paid += avail * p['split']; a.payouts += 1; a.since = 0.0
                        first_pay = s if first_pay is None else first_pay
        # seats
        live = [a for a in accts if not a.dead and a.stage == 'funded']
        for a in accts:
            if a.waiting and not a.dead:
                n_same = sum(1 for b in live if b.plan == a.plan)
                n_b = sum(1 for b in live if b.p['kind'] == 'builder')
                if n_same < CAPS[a.plan] and len(live) < 5 and not (strict_one_builder and a.p['kind'] == 'builder' and n_b >= 1):
                    a.waiting = False; a.to_funded(); live.append(a)
        # deaths -> replacement eval (owner rule 12-21: a replacement only after a loss)
        for i, a in enumerate(accts):
            if a.dead:
                if a.dead is True:
                    dead_n += 1; dead_ever.add(i)
                if rebuy:
                    accts[i] = Acct(plan=a.plan); fees += a.p['price']
                else:
                    pass
        if all_dead_at is None and len(dead_ever) == len(accts_init):
            all_dead_at = s
        if not rebuy:
            accts = [a for a in accts if not a.dead] or accts
    return dict(fees=fees, paid=paid, net=paid - fees, first_pay=first_pay, blowups=dead_n, all_dead_at=all_dead_at)


def bootstrap(recs, n, rng, block=5):
    out = []
    while len(out) < n:
        i = rng.randrange(0, len(recs) - block)
        out.extend(recs[i:i + block])
    return out[:n]


def summarize(rs, horizon):
    nets = sorted(r['net'] for r in rs); n = len(rs)
    fp = [r['first_pay'] for r in rs if r['first_pay'] is not None]
    return dict(paid_mean=round(st.mean(r['paid'] for r in rs)), fees_mean=round(st.mean(r['fees'] for r in rs)),
                net_mean=round(st.mean(nets)), net_p5=round(nets[int(0.05 * n)]), net_p50=round(nets[n // 2]),
                p_net_neg=round(100 * sum(1 for x in nets if x < 0) / n, 1),
                p_any_pay=round(100 * len(fp) / n, 1), first_pay_med=(sorted(fp)[len(fp) // 2] if fp else None),
                blowups_mean=round(st.mean(r['blowups'] for r in rs), 2),
                p_all_blown=round(100 * sum(1 for r in rs if r['all_dead_at'] is not None) / n, 1),
                per_month=round(st.mean(nets) / (horizon / 21), 0))


TODAY = [  # board 2026-12-22 22:09 ET (MFFU-from-$0 units): profit, floor; fees sunk
    dict(plan='B25', stage='funded', profit=429.0, floor=-117.0, fresh_cost=False),   # ATLAS funded
    dict(plan='B25', stage='eval', profit=155.0, floor=155.0 - 273.0, fresh_cost=False),  # Zlarior 25K #2
    dict(plan='B50', stage='eval', profit=1238.0, floor=1238.0 - 1159.0, fresh_cost=False),  # Zlarior 50K
    dict(plan='R25', stage='eval', profit=238.0, floor=238.0 - 852.0, fresh_cost=False),  # Rapid #1
    dict(plan='R25', stage='eval', profit=-114.0, floor=-114.0 - 866.0, fresh_cost=False),  # Rapid #2
]


def main(paths=1000, seed=1223):
    days = load_days()
    markets = {'2026 H1 (real)': days['H1'], '2026 Jul-Oct (real)': days['H2'], '2021-25 (real)': days['2021-25']}
    base = days['2021-25']
    for e in (0.0, 0.15, 0.30, 0.51):
        markets[f'edge {e:+.2f}R/trade (2021-25 shape)'] = shifted(base, e)
    res = {'built': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'paths': paths, 'tables': {}}
    for mk, recs in markets.items():
        rng = random.Random(seed)
        ps = [bootstrap(recs, 126, rng) for _ in range(paths)]
        t = {}
        for N in range(1, 6):
            init = [dict(plan=p) for p in SEAT_ORDER[:N]]
            t[f'fresh N={N} 6mo'] = summarize([run_path(p, init) for p in ps], 126)
        t['TODAY 5 accts 6mo'] = summarize([run_path(p, TODAY) for p in ps], 126)
        t['TODAY 5 accts Jan (19 sess)'] = summarize([run_path(p[:19], TODAY) for p in ps], 19)
        t['TODAY strict 1 Builder funded 6mo'] = summarize([run_path(p, TODAY, strict_one_builder=True) for p in ps], 126)
        t['TODAY if trading Dec 23-31 (5 sess)'] = summarize([run_path(p[:5], TODAY) for p in ps], 5)
        res['tables'][mk] = t
        print(mk, json.dumps({k: (v['net_mean'], v['p_net_neg'], v['p_all_blown'], v['p_any_pay']) for k, v in t.items()}))
    json.dump(res, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
