import json,os
r=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results.json')))
for n,b in r['books'].items():
    print(f"{n:22s}",' | '.join(f"{p['period'][:9]} {p['net']:+d} pf{p.get('pf')} n{p.get('trades')} dd{p['dd']}" for p in b['account']),'| best mo',b['best_month_share'],'drop5',b['drop5days'],'sh',b['sharpe'])
    print(' '*16,'exact',' | '.join(f"{p['net']:+d} pf{p.get('pf')}" for p in b['exact']))
for k in ('random8','persistence','nulls','es','corr','hindsight_rules'): print(k,json.dumps(r[k]))
for pn,x in r['mffu'].items():
    for a,y in x.items():
        for n,v in y.items(): print(pn,a,f"{n:22s}",v)
P=r['picks']['MAIN']; print({k:v for k,v in P.items() if k[-2:] in('01','07')})
