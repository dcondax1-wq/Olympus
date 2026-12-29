"""Part 2: is the LIT backtest wrong? Every check prints its size in $ at one micro."""
from common import *
import random,collections,copy
from engine.data import Bars
P=live_params(); D=data(); M,C,B1,B5=D['M'],D['C'],D['B1'],D['B5']; out={}; runs=0
L=run(P); L5=run(P,'5m'); runs+=2
# 1 ---- look-ahead: rebuild setups with every later bar deleted (the entry bar keeps only its open)
rnd=random.Random(7); K=[z for z in C if z['day']>='2022-03-01']; pick=rnd.sample(K,120)+rnd.sample([z for z in K if z['day']>='2026-01-01'],80); bad=[]; keys=('i','dir','ext_i','sweep_i','entry_d','ext_d','ref_d','depth_atr','disp','swept','idm_a','bars')
b=M.b
for z in pick:
    e=z['entry_i']; a=max(0,e+1-276*75); w=b.slice(a,e+1)
    w=Bars(w.sym,w.tf,w.t.copy(),w.o.copy(),w.h.copy(),w.l.copy(),w.c.copy(),w.v.copy(),w.mod,w.tday,w.dow,w.date_str)
    w.h[-1]=w.l[-1]=w.c[-1]=w.o[-1]; w.v[-1]=0
    m=lit.Market(bars=w); c=[x for x in lit.candidates(m,ref='cisd') if x['i']+a==z['i'] and x['dir']==z['dir']]
    if not c: bad.append((z['day'],z['mod'],'missing')); continue
    x=c[0]
    for k in keys:
        u,v=x[k],z[k]
        if k in('i','ext_i','sweep_i'): u+=a
        if k in('depth_atr','disp'): same=abs(u-v)<.01
        elif k=='idm_a': same=len(u)==len(v)
        else: same=u==v
        if not same: bad.append((z['day'],z['mod'],k,u,v))
    if abs((m.ctx[-1].get('vix_move') or 0)-(M.ctx[z['k']].get('vix_move') or 0))>.01: bad.append((z['day'],'vix'))
print('1 look-ahead: 200 setups rebuilt without the future, differences:',len(bad),bad[:6]); out['lookahead']=dict(tested=200,different=len(bad),list=[str(x) for x in bad[:20]])
# 2 ---- two setups on one day: the backtest takes the earlier SETUP, live takes the earlier FILL
def order_live(tf=None):
    B=B5 if tf=='5m' else None; res=[]; by=collections.defaultdict(list)
    for z in C: by[z['day']].append(z)
    have={t['day']:t for t in (L5 if tf=='5m' else L)}; ch=[]
    for d,t in have.items():
        alone=[]
        for z in by[d]:
            if z['entry_t']>t['entry_t']: break
            r=run(P,tf,cands=[z]); 
            if r: alone+=r
        f=min(alone,key=lambda x:x['entry_t']) if alone else t
        if f['entry_t']!=t['entry_t']: ch.append((d,usd(t),usd(f)))
    return ch
ch=order_live(); print('2 day order: days where a later setup would have filled first:',len(ch),'$ backtest',round(sum(x[1] for x in ch)),'$ live order',round(sum(x[2] for x in ch)),ch[:8]); out['order']=dict(days=len(ch),bt=round(sum(x[1] for x in ch)),live=round(sum(x[2] for x in ch)))
# 3 ---- stops that price jumped over, targets only touched
g=collections.defaultdict(lambda:[0,0.]); tt=collections.Counter()
for t in L:
    B=B1 if t['tf']==1 else B5; hi,lo,c,o=B.dirs(t['dir']); k=int(np.searchsorted(B.t,t['exit_t']-B.secs)); s='2021-25' if t['day']<'2026' else '2026'
    if t['exit'] in('STOP','BE') and B.t[k]>t['entry_t']:
        lev=t['entry_px']*t['dir']+pts(t)+lit.SLIP
        if o[k]<lev-1e-9: g[s][0]+=1; g[s][1]+=(lev-o[k])*2
    if t['exit']=='TARGET': tt[(s,'touched only' if abs(hi[k]-t['target_px']*t['dir'])<.2 else 'traded through')]+=1
print('3 stop filled better than the market allowed (trades, $):',dict(g),' targets:',dict(tt)); out['gaps']={k:[v[0],round(v[1])] for k,v in g.items()}; out['targets']={f'{a}|{b}':n for (a,b),n in tt.items()}
# 4 ---- same 2026 days on 1-minute and on 5-minute bars
A={t['day']:t for t in L if t['day']>='2026'}; F={t['day']:t for t in L5 if t['day']>='2026'}; both=[d for d in A if d in F]; same=[d for d in both if A[d]['dir']==F[d]['dir'] and abs(A[d]['entry_t']-F[d]['entry_t'])<=900]
print('4 2026 trades: 1m',len(A),round(sum(map(usd,A.values()))),'$ | 5m',len(F),round(sum(map(usd,F.values()))),'$ | same trade',len(same),'1m $',round(sum(usd(A[d]) for d in same)),'5m $',round(sum(usd(F[d]) for d in same)),'| only 1m',len(A)-len(same),round(sum(usd(A[d]) for d in A if d not in same)),'| only 5m',len(F)-len(same),round(sum(usd(F[d]) for d in F if d not in same)))
out['tf']=dict(n1=len(A),usd1=round(sum(map(usd,A.values()))),n5=len(F),usd5=round(sum(map(usd,F.values()))),same=len(same),same1=round(sum(usd(A[d]) for d in same)),same5=round(sum(usd(F[d]) for d in same)))
# 5 ---- VIX band on real prices (additive back-adjustment lifts old prices by up to 36%)
R=json.load(open(os.path.join(ROOT,'data','NQ_rolls.json')))['rolls']; sv=[x.get('vix_move') for x in M.ctx]
for x in M.ctx:
    if x.get('vix_move'): 
        adj=sum(r['gap'] for r in R if r['switch_t']>M.t[x['s']]); x['vix_move']*=(x['open18']-adj)/x['open18']
Tv=run(P); runs+=1; show('5 LIT, VIX band on real prices',table(Tv)); show('  LIT as coded',table(L)); out['vix_true']=table(Tv); out['live']=table(L); out['live_5m']=table(L5)
for x,v in zip(M.ctx,sv):
    if v: x['vix_move']=v
# 6 ---- late entries and cost levels
for n in(1,5): T=run({**P,'entry_delay':n}); runs+=1; show(f'6 entry {n} bar(s) late',table(T)); out[f'late{n}']=table(T)
for nm,ti,to,cm in(('engine 1/1 $1.40',1,1,1.4),('real 4/2 $1.90',4,2,1.9),('worst 8/4 $1.90',8,4,1.9)):
    S={s:stat([t['day'] for t in L],[usd(t,ti,to,cm) for t in L],a,z) for s,a,z in SP}; show('7 costs '+nm,S); out['cost '+nm]=S
# 8 ---- how much rests on a few trades; the size rule
for s,a,z in SP:
    x=sorted((usd(t) for t in L if a<=t['day']<=z),reverse=True)
    if s in MAIN: print('8',s,'net',round(sum(x)),'without best 5',round(sum(x[5:])),'without best 10',round(sum(x[10:])))
    out['wo10 '+s]=round(sum(x[10:]))
out['runs']=runs; save('bugs',out)
