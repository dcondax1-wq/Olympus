import sys,random,itertools,collections; import numpy as np
from run import *
which=sys.argv[1]
B=days('NQ'); S._D['d']=B
SPN=[s for s in SP if s[0] in('2021-25','26H1','JulOct16','FRESH','all')]
def tot(B,W,ti=4,to=2,pv=2.,comm=1.9,risk=None): return {n:sum(pnl(w,ti,to,pv,comm,risk) for w in W if a<=B.days[w['k']]<=z) for n,a,z in SPN}
if which=='twins':
    for nm,c in(('P',P),('J',J)):
        W=S.run_na(c,B=B); x=np.array([pnl(w,4,2,2.,1.9) for w in W]); print(nm,'n',len(x),'mean $',round(x.mean(),2),'t',round(x.mean()/(x.std(ddof=1)/len(x)**.5),2)); 
        D=collections.defaultdict(float)
        for w,v in zip(W,x): D[w['k']]+=v
        y=np.array(list(D.values())); print('  by day t',round(y.mean()/(y.std(ddof=1)/len(y)**.5),2),'day sd',round(y.std()),'trade days',len(y),'of',len(B.days))
        for q in(5,10,20): z=np.sort(x)[:-q]; print('  without best',q,round(z.sum()))
        for d in(1,-1): print('  ', 'longs' if d>0 else 'shorts',{k:round(v) for k,v in tot(B,[w for w in W if w['dir']==d]).items()})
        real=tot(B,W); rnd=random.Random(5); beat=collections.Counter(); N=400; acc=collections.defaultdict(list)
        for _ in range(N):
            T=[]
            for w in W:
                k=w['k']; j=rnd.choice(S.CHECKS[:11]); d=w['dir'] if rnd.random()<.5 else -w['dir']; e=B.O[k,j+1]+d*.25; stop=e-d*w['risk']
                t=S.walk(B,k,j,d,stop,'trail' if c['exit']=='trail' else 'fixed',trail=S.na_trail(B,c['vm'],14,d),upd=c['upd'])
                if t: T.append(t)
            s=tot(B,T)
            for n in s: beat[n]+=s[n]>=real[n]; acc[n].append(s[n])
        print('  twins: ',{n:(round(np.mean(acc[n])),'p',round((beat[n]+1)/(N+1),3)) for n in real},'real',{n:round(v) for n,v in real.items()})
if which=='grid':
    pos=collections.Counter(); n=0; V=collections.defaultdict(list)
    for cid,c in S.na_grid():
        if c['vxn']: continue
        s=tot(B,S.run_na(c,B=B)); n+=1
        for k,v in s.items(): pos[k]+=v>0; V[k].append(v)
        if all(v>0 for v in s.values()): pos['every span']+=1
    print(n,'neighbours, making money:',dict(pos),'median $',{k:round(np.median(v)) for k,v in V.items()})
if which=='late':
    for nm,c in(('P',P),('J',J)):
        W=S.run_na(c,B=B); T=[]
        for w in W:
            k,j,d=w['k'],w['j'],w['dir']
            t=S.walk(B,k,j+1,d,w['stop0'],'trail' if c['exit']=='trail' else 'fixed',trail=S.na_trail(B,c['vm'],14,d),upd=c['upd'])
            if t: T.append(t)
        print(nm,'5 minutes late',len(T),{n:round(v) for n,v in tot(B,T).items()})
if which=='es':
    import inspect
    src=inspect.getsource(S.run_na).replace('max(10.0, 0.25 * sg)','max(2.5, 0.25 * sg)'); exec(src,S.__dict__)
    B=days('ES'); S._D['d']=B
    for nm,c in(('P',P),('J',J)):
        W=S.run_na(c,B=B); print('ES floor 2.5',nm,len(W),'median stop',round(np.median([w['risk'] for w in W]),1)); print('   '+'\n   '.join(table(B,W,2,1,5.,1.9,None)))
