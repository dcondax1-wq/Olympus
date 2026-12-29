"""Part 4: LIT-LITE (textbook sweep and turn, no tuned filters) and CORE-LIT. 1 MNQ, honest costs. python -X utf8 lite.py [grid|core|checks]"""
from common import *
import random,sys
from engine.data import load
TEXT={a+b for a in('pd','pw') for b in 'hl'}|{'asia20_h','asia20_l','lon25_h','lon25_l'}
def walk(B,k,d,entry,stop,tg,day,limit=False,flat=955):
    hi,lo,c,o=B.dirs(d); worst=0.; k0=k
    while k<B.n and B.day[k]==day and B.mod[k]<1080:
        if B.mod[k]>=flat: return k,float(o[k])-.25,'EOD',min(worst,float(o[k])-entry)
        worst=min(worst,float(lo[k])-entry)
        if lo[k]<=stop: 
            px=stop if k==k0 else min(stop,float(o[k])); return k,px-.25,'STOP',min(worst,px-entry)
        if tg is not None and hi[k]>=tg+.25 and not(limit and k==k0): return k,tg,'TARGET',worst      # a target must be traded through by a tick
        k+=1
    return k-1,float(c[k-1])-.25,'EOD',worst
def trades(M,C,Bs,rr=2.,names=TEXT,entry='market',maxd=99,late=0,maxrisk=125.,win=(120,930),B1=None):
    out=[]; busy=-1; nd={}
    for z in C:
        if not win[0]<=z['mod']<win[1] or z['entry_t']<=busy or nd.get(z['day'],0)>=maxd: continue
        if names is not None and not set(z['sw'])&names: continue
        d=z['dir']; day=int(M.day_of[z['entry_i']]); B=B1 if B1 is not None and day in B1.full else Bs; stop=z['ext_d']-.25; k=int(np.searchsorted(B.t,z['entry_t']+late*300)); hi,lo,c,o=B.dirs(d)
        if k>=B.n or B.day[k]!=day or B.mod[k]>=955: continue
        if late and lo[int(np.searchsorted(B.t,z['entry_t'])):k].min()<=stop: continue
        if entry=='market': en=float(o[k])+.25; lim=False
        else:
            L=min(float(z['ref_d']),z['trig_c']); r=L-stop; f=None; j=k
            while j<B.n and B.day[j]==day and B.mod[j]<955 and B.t[j]<z['entry_t']+1800:
                if lo[j]<=L-.25: f=j; break
                if rr and hi[j]>=L+rr*r: break
                j+=1
            if f is None: continue
            k=f; en=min(L,float(o[k])); lim=True
        risk=en-stop
        if risk<=0 or risk>maxrisk: continue
        x,px,why,w=walk(B,k,d,en,stop,None if not rr else en+rr*risk,day,lim)
        out.append(dict(day=z['day'],entry_t=int(B.t[k]),exit_t=int(B.t[x])+B.secs,dir=d,risk_pts=round(risk,2),pts=round(px-en,2),mae=round(w,2),exit=why,entry_px=round(en*d,2),stop_px=round(stop*d,2),exit_px=round(px*d,2),lim=lim,mod=int(B.mod[k]),k=day)); busy=int(B.t[x]); nd[z['day']]=nd.get(z['day'],0)+1
    return out
def money(t,ti=4,to=2,pv=2.,comm=1.9): return (t['pts']-(0 if t.get('lim') else (ti-1)*.25)-((to-1)*.25 if t['exit']!='TARGET' else 0))*pv-comm
def tab(T,ti=4,to=2,**k): return {n:stat([t['day'] for t in T],[money(t,ti,to,**k) for t in T],a,z) for n,a,z in SP}
def eng(T): return [dict(day=t['day'],entry_t=t['entry_t'],exit_t=t['exit_t'],dir=t['dir'],risk_pts=t['risk_pts'],pts=pts(t),mae=min(0.,(t['low']+1.4)/2),exit=t['exit'],entry_px=t['entry_px'],stop_px=t['stop_px'],exit_px=round((t['entry_px']*t['dir']+pts(t))*t['dir'],2),lim=False) for t in T]
CORE=dict(depth=-1e9,disp=-1e9,idm_a=None,monday=False,cisd1m=None,t_check=None)
def evals(T,edge=True,N=2000,H=252,seed=3,ti=4,to=2):
    """Builder 50K from a fresh start: +$3,000 before the day-end trailing floor of $2,000 (stops at +$100); open losses count."""
    by={}; m=np.mean([money(t,ti,to) for t in T])
    for t in T: by.setdefault(t['day'],[]).append(t)
    ds=[]
    for d in data()['days']:
        if d<T[0]['day']: continue
        c=lo=0.
        for t in by.get(d,[]): lo=min(lo,c+t['mae']*2-1.9-(ti-1)*.5); c+=money(t,ti,to)-(0 if edge else m); lo=min(lo,c)
        ds.append((c,lo))
    r=random.Random(seed); P=F=0; days=[]
    for _ in range(N):
        x,fl,seq=0.,-2000.,[]
        while len(seq)<H: i=r.randrange(len(ds)-5); seq+=ds[i:i+5]
        for j,(c,lo) in enumerate(seq[:H]):
            if x+lo<=fl: F+=1; break
            x+=c; fl=min(100.,max(fl,x-2000.))
            if x>=3000: P+=1; days.append(j+1); break
    return dict(pass_pct=round(100*P/N),fail_pct=round(100*F/N),median_days=int(np.median(days)) if days else None)
def rand(T,rr,draws=300,seed=5,same_side=True):
    """Same day, side, stop size and exits, at a random time 02:00-15:30."""
    D=data(); M=D['M']; B=D['B5']; rng=np.random.default_rng(seed); X=np.zeros((len(T),draws))
    for q,t in enumerate(T):
        k=[i for i,(d,s,e) in enumerate(M.days) if d==t['day']][0] if 'k' not in t else t['k']; _,s,e=M.days[k]; md=M.mod[s:e]; ii=np.flatnonzero((md>=120)&(md<960))+s
        sds=[t['dir']] if same_side else [1,-1]; pick=rng.integers(0,len(sds),draws); R=[]
        st=np.flatnonzero(M.mod[ii]<930); 
        for d in sds:
            hi,lo,c,o=(x[ii] for x in B.dirs(d)); fl=np.flatnonzero(M.mod[ii]>=955); fl=fl[0] if len(fl) else len(ii); n=fl; en=o[st]+.25; sp=en-t['risk_pts']; tg=en+(rr or 1e6)*t['risk_pts']
            on=np.arange(n)[None,:]>=st[:,None]; a=(lo[None,:n]<=sp[:,None])&on; b=(hi[None,:n]>=tg[:,None]+.25)&on
            ia=np.where(a.any(1),a.argmax(1),10**6); ib=np.where(b.any(1),b.argmax(1),10**6); last=(o[fl] if fl<len(ii) else c[-1])-.25
            px=np.where((ia<=ib)&(ia<10**6),np.minimum(sp,np.where(ia>st,o[np.minimum(ia,n-1)],1e9))-.25,np.where(ib<10**6,tg,last)); tgt=(ib<ia)
            R.append((px-en-.75-np.where(tgt,0,.25))*2-1.9)
        j=rng.integers(0,len(st),draws); X[q]=np.stack(R)[pick,j]
    return X
if __name__=='__main__':
    w=sys.argv[1] if len(sys.argv)>1 else 'grid'; D=data(); M,C,B5,B1=D['M'],D['C'],D['B5'],D['B1']; out={}
    if w=='grid':
        for nm,ns in(('textbook',TEXT),('all levels',None)):
            for en in('market','limit'):
                for rr in(1.,1.5,2.,3.,None):
                    T=trades(M,C,B5,rr,ns,en); S=tab(T); out[f'{nm}|{en}|{rr or "to close"}']=S; show(f'{nm} {en} {rr or "to close"}'+('  <== LITE' if (nm,en,rr)==('textbook','market',2.) else ''),S)
        T=trades(M,C,B5,2.,TEXT,'market',B1=B1); S=tab(T); out['LITE on 1m bars in 2026']=S; show('LITE, 1m bars in 2026',S); save('lite_grid',out)
    if w=='core':
        for n in(1,2,99):
            for tf in(None,'5m'):
                T=run({**live_params(),**CORE,'max_per_day':n},tf); S=table(T); out[f'{n}|{tf or "1m in 2026"}']=S; show(f'CORE-LIT {n} a day, {tf or "1m in 2026"}',S)
        save('core',out)
