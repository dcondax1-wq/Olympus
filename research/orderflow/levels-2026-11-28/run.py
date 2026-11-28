import sys,json,datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0,'research/orderflow/monfix'); sys.path.insert(0,'.')
import run as M
R=M.load('data/pc_days'); B,_,_=M.P._mods()
days=[d for d in sorted(R) if dt.date.fromisoformat(d).weekday()<5 and d not in M.SKIP and B.has_rth(B.Day(d,R[d]))]
rows,_=M.rows_for(R,days,'after')
tr,Rk,Uk=M.book(rows,'first','e5')
ET=ZoneInfo('America/New_York')
T=[]
for r in tr:
    t=dt.datetime.fromtimestamp(r['t_sig'],ET)
    stop=abs(r['fill_e5']-r['stop'])
    T.append(dict(day=r['day'],level=r['level'],lvtype={'pdh':'PDH/PDL','pdl':'PDH/PDL','onh':'Globex H/L','onl':'Globex H/L','orh':'ORB H/L','orl':'ORB H/L'}.get(r['level'],'other'),
      side='long' if r['d']==1 else 'short',time=t.strftime('%H:%M'),mod=t.hour*60+t.minute,stop_pts=round(stop,2),vz=r['vz'],dz=r['dz'],
      R=r['R_e5'],usd=r['usd_1_e5'],how=r['how_e5'],why=r['why_e5']))
def agg(xs):
    n=len(xs); 
    if not n: return dict(n=0)
    u=[x['usd'] for x in xs]; R=[x['R'] for x in xs]
    gw=sum(a for a in u if a>0); gl=-sum(a for a in u if a<0)
    return dict(n=n,win_pct=round(100*sum(1 for a in R if a>0)/n,1),mean_R=round(sum(R)/n,2),usd=round(sum(u)),usd_per_trade=round(sum(u)/n),pf=round(gw/gl,2) if gl else None)
def grp(key,f=None):
    g={}
    for x in T: g.setdefault(f(x) if f else x[key],[]).append(x)
    return {str(k):agg(v) for k,v in sorted(g.items(),key=lambda kv:str(kv[0]))}
def tb(x):
    m=x['mod']; return '09:30-10:30' if m<630 else '10:30-12:00' if m<720 else '12:00-16:00' if m<960 else 'outside RTH (<09:30 / >=16:00)'
import statistics as st
sp=sorted(x['stop_pts'] for x in T); q=[sp[len(sp)//3],sp[2*len(sp)//3]]
def sb(x): return f"small <{q[0]:.0f}pt" if x['stop_pts']<q[0] else f"mid {q[0]:.0f}-{q[1]:.0f}pt" if x['stop_pts']<q[1] else f"wide >={q[1]:.0f}pt"
vzs=sorted(x['vz'] for x in T); dzs=sorted(abs(x['dz']) for x in T)
vm=st.median(vzs); dm=st.median(dzs)
def ab(x): return ('volume z high' if x['vz']>=vm else 'volume z low')
def ad(x): return ('|delta z| high' if abs(x['dz'])>=dm else '|delta z| low')
out=dict(source='after-fix first-of-day E5 book, 1 micro, costs in',label='IN-SAMPLE, 43 days / 39 trades; no rule change',total=agg(T),
 by_level=grp('level'),by_level_type=grp('lvtype'),by_side=grp('side'),by_time=grp(None,tb),by_stop=grp(None,sb),stop_cuts_pts=q,
 by_volz=grp(None,ab),by_deltaz=grp(None,ad),vz_median=vm,absdz_median=dm,
 by_level_type_side=grp(None,lambda x:x['lvtype']+' '+x['side']),
 by_exit=grp('why'),by_entry=grp('how'),trades=T)
json.dump(out,open('research/orderflow/levels-2026-11-28/results.json','w') if __import__('os').makedirs('research/orderflow/levels-2026-11-28',exist_ok=True) is None else None,indent=1)
for k in ['total','by_level','by_level_type','by_side','by_time','by_stop','by_volz','by_deltaz','by_level_type_side','by_exit','by_entry']:
    print(k); v=out[k]
    print(v if k=='total' else '\n'.join(f"  {a:34s} {b}" for a,b in v.items()))
print(q,vm,dm)
