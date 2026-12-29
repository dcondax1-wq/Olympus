"""The news calendar file (data/news/events.csv): what is missing, what it does to LIT, what it did live. Findings only. python -X utf8 newsfile.py"""
from common import *
E=pd.read_csv(os.path.join(ROOT,'data/news/events.csv')); V=pd.read_csv(os.path.join(ROOT,'research/quant/events/calendar_verified.csv')); V=V[V['use']]; A=pd.read_csv(os.path.join(ROOT,'data/news/ff_archive.csv')); out={}
kind=lambda s:'cpi' if s.startswith('CPI') else 'nfp' if s.startswith('Non-Farm Payrolls') else 'fomc' if s.startswith('FOMC rate') else None
F=E.assign(k=E.event.map(kind)).dropna(subset=['k']); core=('cpi','nfp','fomc')
file_days={k:set(F[F.k==k].date) for k in core}; full={k:set(V[V.kind==k].date)|file_days[k] for k in core}; a0,z0='2021-10-18','2023-09-30'
out['missing 2021-10-18..2023-09-30']={k:len({d for d in full[k]-file_days[k] if a0<=d<=z0}) for k in core}; out['missing after']={k:sorted(d for d in full[k]-file_days[k] if d>z0) for k in core}
out['first day in the file']={k:min(file_days[k]) for k in core}
hi=E[E.impact=='high']; ah=A[A.impact=='high']; name=lambda s:s.startswith(('FOMC','CPI','Core CPI')) or 'Non-Farm Payrolls' in s
out['extra high days']={'file':sorted({d for d,e in zip(hi.date,hi.event) if not name(e)}),'feed archive':sorted({d for d,e in zip(ah.date,ah.event) if not name(e)})}
out['CPI 2026-10-14']={'in the file':'2026-10-14' in file_days['cpi'],'in the feed archive':bool(((A.date=='2026-10-14')&A.event.str.contains('CPI')).any())}
T=run(live_params()); un=lambda D:set().union(*D.values())
show('LIT as it runs',table(T))
for nm,D in(('skip, dates in the file',un(file_days)),('skip, full calendar',un(full))):
    S=table([t for t in T if t['day'] not in D]); show('LIT '+nm,S); out['LIT '+nm]=S
hole=[t for t in T if t['day'] in un(full)-un(file_days)]; out['LIT trades on missing days']=dict(n=len(hole),usd=round(sum(usd(t) for t in hole))); print('LIT trades on days missing from the file',out['LIT trades on missing days'])
ts=lambda d,h:int(pd.Timestamp(f'{d} {h}',tz='America/New_York').timestamp()); R=sorted({ts(d,h) for d,h in zip(pd.concat([hi.date,ah.date]),pd.concat([hi.time_et,ah.time_et]))}|{ts(d,'08:30') for k in('cpi','nfp') for d in full[k]})
near=lambda t:any(abs(t-r)<=120 for r in R)
at=json.load(open(os.path.join(ROOT,'research/runs/atlas_base.json'))); ak=[dict(zip(at['trade_cols'],x)) for x in at['trades']]
W=json.load(open(os.path.join(ROOT,'tools/web_public/trading/trades.json')))['trades']; live=[t for t in W if t['src'] in('live','paper')]; xd=set(out['extra high days']['file'])|set(out['extra high days']['feed archive'])
out['entries within 2 min of any high release']={'LIT backtest':[t['day'] for t in T if near(t['entry_t'])],'of':len(T),'ATLAS stored backtest':[t['day'] for t in ak if near(t['entry_t'])],'of ':len(ak),'live and paper rows':[(t['bot'],t['day'],t['hm']) for t in live if near(t['t'])],' of':len(live)}
out['live or paper trades on extra days']=[(t['bot'],t['day'],t['hm'],t['src']) for t in live if t['day'] in xd]; out['LIT backtest trades on extra days']=[(t['day'],round(usd(t))) for t in T if t['day'] in xd]
for k,v in out.items():
    if not k.startswith('LIT skip'): print(k,v)
save('news_file',out)
