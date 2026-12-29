"""LITE's trades run again through the repo's other simulator (tools/quant/harness.py): same entries, stops, targets, 15:55 exit, 1 tick a side, $1.90."""
from lite import *
from tools.quant import harness as Q
D=data(); T=trades(D['M'],D['C'],D['B5'],2.,TEXT); S=[]
for t in T:
    en=t['entry_px']-.25*t['dir']; et=pd.Timestamp(t['entry_t'],unit='s',tz='UTC').tz_convert('America/New_York')
    S.append(dict(time=t['entry_t'],side=t['dir'],stop=t['stop_px'],target=t['entry_px']+2*t['risk_pts']*t['dir']+.25*t['dir'],exit_time=int(et.normalize().replace(hour=15,minute=55).timestamp())))
r=Q.simulate(pd.DataFrame(S),'NQ'); print('harness trades',len(r),'lite',len(T)); m=r.set_index('entry_t'); d=[]
for t in T:
    if t['entry_t'] not in m.index: d.append((t['day'],'missing')); continue
    h=m.loc[t['entry_t']]; a=money(t,1,1); b=h.usd+(0 if t['exit']!='TARGET' else 0)     # the harness charges a tick on targets too, and its target here is one tick farther
    if abs(a-b)>.01: d.append((t['day'],t['exit'],h.reason,round(a,2),round(float(b),2)))
print('differences',len(d),d[:8]); print('lite $',round(sum(money(t,1,1) for t in T)),'harness $',round(r.usd.sum()))
save('verify',dict(lite=len(T),harness=len(r),different=len(d),lite_usd=round(sum(money(t,1,1) for t in T)),harness_usd=round(float(r.usd.sum()))))
