"""Why most setups that pass every filter never become a trade (LIT's entry), and what they would have made at market."""
from common import *
import collections
P=live_params(); D=data(); M,C,B1,B5=D['M'],D['C'],D['B1'],D['B5']; W=collections.defaultdict(collections.Counter); ok=[]
for z in C:
    if not lit.setup_ok(z,P) or lit.monday_block(M,z): continue
    ep=min(float(z['ref_d']),z['trig_c']); st=z['ext_d']-P['stop_buf']; r=ep-st
    if not P['min_stop']<=r<=P['max_stop']: continue
    v=lit.targets_x(M,z,P).get('vix'); 
    if not v or v[0]+z['entry_d']-ep<1.5*r: continue
    tg=ep+min(v[0]+z['entry_d']-ep,8*r); use=int(M.day_of[z['entry_i']]) in B1.full; B=B1 if use else B5; hi,lo,c,o=B.dirs(z['dir']); k=int(np.searchsorted(B.t,z['entry_t'])); day=int(M.day_of[z['entry_i']])
    t=run(P,cands=[z]); s=[n for n,a,b in SP if a<=z['day']<=b]
    if t: why='filled'
    else:
        why='price never came back to the entry level in 30 min'; tap=None
        while k<B.n and B.day[k]==day and B.mod[k]<955:
            if tap is None and B.t[k]>=z['entry_t']+1800: break
            if lo[k]<=st: why='sweep extreme broken first'; break
            if tap is None and lo[k]<=ep: tap=k
            if tap is None and hi[k]>=tg: why='target reached without us'; break
            if tap is not None:
                why='touched, but no small shift in 22 min'
                if k-tap>(22 if use else 4): break
                lk=tap+int(np.argmin(lo[tap:k+1])); cz=lit._cisd_level(c,o,lk)
                if cz and k>lk and c[k]>cz[0]: why='shift came, but too far from the stop (under 1.5R or over 89 points)'; break
            k+=1
    for n in s: W[n][why]+=1
    ok.append((z,why))
for n in ('2021-25','26 Jan-Jun','26 Jul-Dec'):
    tot=sum(W[n].values()); print(n,tot,{k:f"{v} ({100*v/tot:.0f}%)" for k,v in W[n].most_common()})
save('nofill',{n:dict(W[n]) for n in W})
