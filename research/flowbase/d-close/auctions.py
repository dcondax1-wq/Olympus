"""Parts 1-3 of PREREG.md. python auctions.py RAWDIR [--smoke]   (RAWDIR = output of fetch.sh; only statistics are written here)"""
import sys,os,glob,json,itertools
import numpy as np, pandas as pd
RAW=sys.argv[1]; SM='--smoke' in sys.argv; H=os.path.dirname(os.path.abspath(__file__)); R=f'{H}/../../..'
DAY={'S112825-v50':'2025-11-28','S120825-v50':'2025-12-08','S120925-v50':'2025-12-09','S121025-v50':'2025-12-10','S121125-v50':'2025-12-11','S121225-v50':'2025-12-12',
 'S121625-v50':'2025-12-16','S121725-v50':'2025-12-17','S121825-v50':'2025-12-18','itch50_05_15':'2026-05-15','itch50_05_18':'2026-05-18','S061226-v50':'2026-06-12','S050922-v50-NOII':'2022-05-09'}
BIG=['NVDA','AAPL','MSFT','AVGO','AMZN','GOOGL','GOOG','META','TSLA','NFLX','PLTR','COST','AMD','MU','CSCO']
hm=lambda s:sum(int(x)*m for x,m in zip(s.split(':'),(3600,60,1)))
SG={'B':1,'S':-1}
def load(n):
    c=f'{RAW}/{n}.pkl'
    if os.path.exists(c): return pd.read_pickle(c)
    f=pd.read_csv(f'{RAW}/{n}.noii.csv',keep_default_na=False,dtype={'stock':'category','dir':'category','cross':'category'})
    f=f[f.cross.isin(['O','C'])]; f['s']=f.t/1e9; f['sg']=f.dir.astype(str).map(SG).fillna(0); f['usd']=f.sg*f.imb*f.ref/1e4; f['pusd']=f.paired*f.ref/1e4; f['ref']/=1e4
    f=f[['s','stock','cross','paired','imb','sg','usd','pusd','ref','near','far']]; q=pd.read_csv(f'{RAW}/{n}.cross.csv',keep_default_na=False); q['s']=q.t/1e9; q['price']/=1e4
    x=pd.read_csv(f'{RAW}/{n}.sec.csv'); v=pd.read_csv(f'{RAW}/{n}.vol.csv').set_index('stock').shares
    M={}
    for k,g in x.groupby('stock'):
        m=np.where((g.bid>0)&(g.ask>0)&(g.ask>g.bid),(g.bid+g.ask)/2e4,np.nan); M[k]=pd.Series(m,index=g.sec.values).reindex(range(32400,57901)).ffill()
    r=(f,q,M,v); pd.to_pickle(r,c); return r
def snap(f,cross,t): # last message of each name with time <= t
    z=f[(f.cross==cross)&(f.s<=t)]; return z.groupby('stock',observed=True).tail(1).set_index('stock')
def D(z,g):
    z=z[z.index.isin(g)] if g is not None else z; return float(z.usd.sum())
def px(M,k,t): # mid as of time t (state at the end of the second before)
    return M[k].get(t-1,np.nan) if k in M else np.nan
def signflip(a):
    a=np.asarray(a,float); a=a[~np.isnan(a)]; n=len(a)
    if n<2: return n,np.nan,np.nan,np.nan
    S=np.array(list(itertools.product([-1,1],repeat=n))) if n<=14 else np.random.default_rng(1).choice([-1,1],(20000,n))
    m=abs((S*a).mean(1)); return n,a.mean(),(m>=abs(a.mean())-1e-12).mean(),a.std(ddof=1)
nq=pd.read_csv(f'{R}/data/NQ_5m.csv').drop_duplicates('time').set_index('time').open
def nqo(day,t): return nq.get(int(pd.Timestamp(day,tz='America/New_York').timestamp())+t,np.nan)
names=[n for n in DAY if os.path.exists(f'{RAW}/{n}.ok')]; names=names[:1] if SM else names
T={}; P={}; desc=[]; react=[]; side=[]
for n in names:
    day=DAY[n]; f,q,M,v=load(n); sh=-10800 if day=='2025-11-28' else 0; C=lambda s:hm(s)+sh
    qc=q[q.cross=='C'].set_index('stock'); qo=q[q.cross=='O'].set_index('stock')
    fc=f[(f.cross=='C')&(f.s<C('16:00:01'))]; 
    if len(qc): # last message before that name's own cross
        cs=fc.stock.astype(str).map(qc.s[~qc.index.duplicated()]); lastc=fc[(fc.s<cs.fillna(1e9))]
    else: lastc=fc
    zz={'c0':snap(f,'C',C('15:50:05')),'c5':snap(f,'C',C('15:55:05')),'cl':lastc.groupby('stock',observed=True).tail(1).set_index('stock'),
        'o5':snap(f,'O',hm('09:25:05')),'o8':snap(f,'O',hm('09:28:05')),'o9':snap(f,'O',hm('09:29:55'))}
    G={'BIG15':BIG,'QQQ':['QQQ'],'ALL':None}; d={g:{k:D(z,s) for k,z in zz.items()} for g,s in G.items()}
    r=lambda a,b:(px(M,'QQQ',b)/px(M,'QQQ',a)-1)*1e4
    N=lambda a,b:(nqo(day,b)/nqo(day,a)-1)*1e4
    mv={'C1':('c0',r(C('15:50:06'),C('15:55:00'))),'C2':('c0',r(C('15:50:06'),C('15:59:50'))),'C3':('c5',r(C('15:55:06'),C('15:59:50'))),'C4':('cl',r(C('16:00:05'),C('16:04:55'))),
        'C5':('c0',N(C('15:55:00'),C('16:00:00'))),'O1':('o8',r(hm('09:28:06'),hm('09:29:55'))),'O2':('o9',r(hm('09:30:05'),hm('09:35:00'))),'O3':('o9',r(hm('09:30:05'),hm('09:45:00'))),
        'O4':('o8',N(hm('09:30:00'),hm('09:35:00'))),'O5':('o8',N(hm('09:30:00'),hm('09:45:00')))}
    for k,(s,m) in mv.items():
        for g in G: T.setdefault((k,g),{})[day]=np.sign(d[g][s])*m
    side.append(dict(day=day,**{f'{g}_{k}':round(x/1e6,1) for g in G for k,x in d[g].items()}))
    # description
    e={'day':day}
    for k,z in zz.items():
        b=z[z.index.isin(BIG)]; e[f'big_paired_{k}']=b.pusd.sum()/1e6; e[f'big_absimb_{k}']=b.usd.abs().sum()/1e6; e[f'all_absimb_{k}']=z.usd.abs().sum()/1e6
    def keep(a,b,mn=1e6):
        j=zz[a][(zz[a].usd.abs()>=mn)].join(zz[b].sg.rename('z'),how='inner'); return float((j.sg==j.z).mean()) if len(j) else np.nan
    e.update(keep_c0_c5=keep('c0','c5'),keep_c0_cl=keep('c0','cl'),keep_c5_cl=keep('c5','cl'),keep_o5_o8=keep('o5','o8'),keep_o8_o9=keep('o8','o9'),n_c0=int((zz['c0'].usd.abs()>=1e6).sum()))
    fc0=f[(f.cross=='C')&f.stock.isin(BIG)]; fo0=f[(f.cross=='O')&f.stock.isin(BIG)]; e['first_c']=fc0.s.min()-sh if len(fc0) else None; e['first_o']=fo0.s.min() if len(fo0) else None
    sz=[qc.shares.get(k,np.nan)/(v.get(k,np.nan)+qc.shares.get(k,np.nan)+qo.shares.get(k,np.nan)) if v.get(k,0) else np.nan for k in BIG]; e['cross_share']=float(np.nanmedian(sz)) if np.isfinite(sz).any() else np.nan
    sz=[qo.shares.get(k,np.nan)/(v.get(k,np.nan)+qc.shares.get(k,np.nan)+qo.shares.get(k,np.nan)) if v.get(k,0) else np.nan for k in BIG]; e['open_share']=float(np.nanmedian(sz)) if np.isfinite(sz).any() else np.nan
    e['cross_usd_big']=float((qc.shares*qc.price)[qc.index.isin(BIG)].sum()/1e6); desc.append(e)
    if 'QQQ' in M:
        for w in (1,5,10,60,300):
            a=abs(r(C('15:50:00'),C('15:50:00')+w)); base=[abs(r(t,t+w)) for t in range(C('14:00:00'),C('15:50:00'),300)]
            react.append(dict(day=day,w=w,signed={g:np.sign(d[g]['c0'])*r(C('15:50:00'),C('15:50:00')+w) for g in G},move=a,base=float(np.nanmean(base)),rank=float((np.array(base)<a).mean())))
    if not len(q): continue
    # stock by stock
    for k,(s,tq) in {'P1':('c0',qc),'P2':('c5',qc),'P3':('o8',qo)}.items():
        z=zz[s]; z=z[(z.ref>=5)&(z.pusd+z.usd.abs()>=1e6)]; j=z.join(tq.price[~tq.index.duplicated()][lambda x:x>0].rename('cp'),how='inner')
        x=j.usd/(j.pusd+j.usd.abs()); y=(j.cp/j.ref-1)*1e4
        P.setdefault(k,[]).append((day,len(j),x.rank().corr(y.rank()),float((np.sign(x)*y)[abs(x)>.3].median())))
    z=zz['c0']; z=z[z.index.isin(BIG)]; a,b=C('15:50:06'),C('15:59:50'); x=z.usd/(z.pusd+z.usd.abs()); y=pd.Series({k:(px(M,k,b)/px(M,k,a)-1)*1e4 for k in z.index})-r(a,b)
    P.setdefault('P4',[]).append((day,len(x),x.rank().corr(y.rank()),float((np.sign(x)*y).mean())))
HALF='2025-11-28'
out={'days':[DAY[n] for n in names],'tests':{},'panel':{}}
for (k,g),x in T.items():
    nn,m,p,sd=signflip(list(x.values())); a=np.array([z for z in x.values() if z==z]); out['tests'][f'{k}|{g}']={'n':nn,'mean_bp':round(m,2),'p':round(p,4),'sd_bp':round(sd,1),'hits':int((a>0).sum())}
    n2,m2,p2,_=signflip([z for dd,z in x.items() if dd!=HALF]); out['tests'][f'{k}|{g}'].update(n_ex_half=n2,mean_ex_half=round(m2,2),p_ex_half=round(p2,4))
    print(k,g,out['tests'][f'{k}|{g}'])
for k,x in P.items():
    ic=[y[2] for y in x]; nn,m,p,sd=signflip(ic); out['panel'][k]={'days':nn,'stocks_per_day':int(np.mean([y[1] for y in x])),'mean_IC':round(m,3),'t':round(m/sd*nn**.5,2) if nn>1 else None,'p':round(p,4) if p==p else None,'days_pos':int(sum(i>0 for i in ic)),'signed_bp':round(float(np.nanmean([y[3] for y in x])),2)}; print(k,out['panel'][k])
de=pd.DataFrame(desc).set_index('day'); ds=pd.DataFrame(side).set_index('day'); print(de.median(numeric_only=True).round(3).to_string()); print(ds.to_string())
out['description_median']={k:round(float(x),3) for k,x in de.median(numeric_only=True).items()}
if react:
    rr=pd.DataFrame(react); out['reaction']={}
    for w,g in rr.groupby('w'): out['reaction'][int(w)]={'abs_move_bp':round(g.move.mean(),2),'ordinary_bp':round(g.base.mean(),2),'days_top':int((g['rank']>=.9).sum()),'signed_big15_bp':round(float(np.mean([s['BIG15'] for s in g.signed])),2),'signed_all_bp':round(float(np.mean([s['ALL'] for s in g.signed])),2)}; print(w,out['reaction'][int(w)])
def tick(n,t0): # addendum B: one event second
    day=DAY[n]; x=pd.read_csv(f'{RAW}/{n}.sec.csv'); x=x[x.stock=='QQQ'].set_index('sec'); b,a=x.loc[t0-1,['bid','ask']]; m=(a+b)/2; o={}
    for w in (1,5): bb,aa=x.loc[t0-1+w,['bid','ask']]; o[f'move{w}']=((aa+bb)/2/m-1)*1e4; o[f'long{w}']=(bb/a-1)*1e4; o[f'short{w}']=(b/aa-1)*1e4
    z=x.loc[t0]; vol=x.buyvol+x.sellvol+x.hidden; o['spread']=(a-b)/m*1e4; o['vol']=z.buyvol+z.sellvol+z.hidden; o['volx']=o['vol']/max(1,vol.loc[t0-600:t0-1].median()); o['bv']=z.buyvol; o['sv']=z.sellvol; return o
jump=[]
for n in names:
    day=DAY[n]
    if day=='2022-05-09': continue
    s0=np.sign(ds.loc[day,'BIG15_c0']); sh=-10800 if day==HALF else 0
    for h in ('15:45:00','15:50:00','15:55:00'):
        o=tick(n,hm(h)+sh); jump.append(dict(day=day,at=h,signed1=s0*o['move1'],signed5=s0*o['move5'],paid1=o['long1'] if s0>0 else o['short1'],flow_with=s0*(o['bv']-o['sv'])/max(1,o['bv']+o['sv']),**{k:o[k] for k in('spread','vol','volx','move1','move5')}))
if jump:
    J=pd.DataFrame(jump); print(J.round(2).to_string()); out['jump']={}
    for h,g in J.groupby('at'):
        for lab,gg in (('all',g),('ex_half',g[g.day!=HALF])):
            if not len(gg): continue
            nn,m,p,_=signflip(gg.signed1.values); out['jump'][f'{h}|{lab}']=dict(n=nn,abs1_bp=round(gg.move1.abs().mean(),2),abs5_bp=round(gg.move5.abs().mean(),2),signed1_bp=round(m,2),p=round(p,4),right=int((gg.signed1>0).sum()),after_paying_spread_bp=round(gg.paid1.mean(),2),spread_bp=round(gg.spread.mean(),2),shares_in_second=int(gg.vol.median()),x_normal_volume=round(gg.volx.median(),1)); print(h,lab,out['jump'][f'{h}|{lab}'])
if not SM: json.dump(out,open(f'{H}/auctions.json','w'),indent=1,default=float); ds.to_json(f'{RAW}/sides.json')
