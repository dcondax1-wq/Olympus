import json, collections, datetime as dt, statistics as st
from zoneinfo import ZoneInfo
ET=ZoneInfo("America/New_York")
R=json.load(open('research/anatomy/trades_atlas.json'))
cols=R['cols']; rows=[dict(zip(cols,r)) for r in R['rows']]
F=json.load(open('research/strats_refresh/atlas.json'))['trades']
sessmap={r['session'] for r in rows}
def sess(h,m):
    t=h*60+m
    return None
# session labels from stored: derive ET minute-of-day ranges
rng=collections.defaultdict(lambda:[1e9,-1])
for r in rows:
    k=r['session']; mod=r['mod']; rng[k][0]=min(rng[k][0],mod); rng[k][1]=max(rng[k][1],mod)
def sess_of(mod):
    for k,(a,b) in rng.items():
        if a<=mod<=b: return k
    return 'other'
for x in F:
    d=dt.datetime.fromtimestamp(x['entry_t'],ET)
    x['mod']=d.hour*60+d.minute; x['session']=sess_of(x['mod']); x['dow']=d.strftime('%a'); x['side']='long' if x['dir']==1 else 'short'
    x['hm']=d.strftime('%H:%M')
def stats(ts):
    n=len(ts)
    if not n: return dict(n=0)
    w=[t for t in ts if t['usd']>0]; l=[t for t in ts if t['usd']<=0]
    gp=sum(t['usd'] for t in w); gl=-sum(t['usd'] for t in l)
    return dict(n=n,net=round(sum(t['usd'] for t in ts),1),win=round(100*len(w)/n),pf=round(gp/gl,2) if gl else None,
                avg=round(sum(t['usd'] for t in ts)/n,1),sumR=round(sum(t['r'] for t in ts),2))
def by(ts,k): 
    g=collections.defaultdict(list)
    for t in ts: g[t[k]].append(t)
    return {a:stats(b) for a,b in sorted(g.items())}
h1=[r for r in rows if '2026-01-01'<=r['day']<='2026-06-30']
h2=[r for r in rows if '2026-07-01'<=r['day']]
base=[r for r in rows if r['day']<='2025-12-31']
def weeks(ts,a,b):
    return round((dt.date.fromisoformat(b)-dt.date.fromisoformat(a)).days/7,1)
out={'fresh':{'span':'2026-10-14..2026-11-26','weeks':weeks(F,'2026-10-14','2026-11-27'),'all':stats(F)}}
for k in ('member','session','side','dow'): out['fresh']['by_'+k]=by(F,k)
out['fresh']['member_x_side']=by([dict(t,ms=t['member']+' '+t['side']) for t in F],'ms')
out['fresh']['without_top_winners']={}
srt=sorted(F,key=lambda t:-t['usd'])
for n in (1,2,3,4): out['fresh']['without_top_winners'][n]=stats(srt[n:])
out['fresh']['top4']=[(t['day'],t['member'],t['usd']) for t in srt[:4]]
out['fresh']['exit_kinds']=by(F,'exit_kind')
out['fresh']['by_month']=by([dict(t,m=t['day'][:7]) for t in F],'m')
out['fresh']['trades_per_week']=round(len(F)/out['fresh']['weeks'],2)
for nm,ts,a,b in (('h1_2026',h1,'2026-01-01','2026-07-01'),('h2_2026_to_oct13',h2,'2026-07-01','2026-10-14'),('y2021_25',[r for r in rows if r['day']<'2026-01-01'],'2021-10-19','2026-01-01')):
    w=weeks(ts,a,b); o={'weeks':w,'all':stats(ts),'trades_per_week':round(len(ts)/w,2)}
    for k in ('member','session','side','dow'): o['by_'+k]=by(ts,k)
    out[nm]=o
json.dump(out,open('research/atlas/fresh-2026-11-28/results.json','w'),indent=1,default=str)
def line(n,s): return f"{n}: n={s.get('n')} net=${s.get('net')} win={s.get('win')}% PF={s.get('pf')} avg=${s.get('avg')}"
print(json.dumps(out['fresh'],indent=0,default=str)[:6000])
for nm in ('h1_2026','h2_2026_to_oct13','y2021_25'):
    o=out[nm];print(nm,o['weeks'],o['trades_per_week'],o['all']);print(o['by_member']);print(o['by_session']);print(o['by_side']);print(o['by_dow'])
print(dict(rng))
