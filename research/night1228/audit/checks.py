"""Checks on LITE, CORE-LIT (one a day) and LIT as it runs. python -X utf8 checks.py [LITE|CORE|LIT|ES]"""
from lite import *
import csv
def full(nm,T,rr,late,rand_ok=True):
    o={'real 4/2':tab(T),'worst 8/4':tab(T,8,4),'before any cost':{n:stat([t['day'] for t in T],[(t['pts']+(0 if t['lim'] else .25)+(.25 if t['exit']!='TARGET' else 0))*2 for t in T],a,z) for n,a,z in SP},**({'late':tab(late)} if late else {})}
    for k in o: show(f'{nm} {k}',o[k])
    print('   years',{y:o['real 4/2'][y]['net'] for y in('2021','2022','2023','2024','2025')},'worst drop',o['real 4/2']['all']['dd'],'losing months',o['real 4/2']['all']['lose_mo'],'| Oct17-Dec',o['real 4/2']['26 Oct17-Dec'])
    o['without best 10']={}
    for s,a,z in SP: x=sorted((money(t) for t in T if a<=t['day']<=z),reverse=True); o['without best 10'][s]=round(sum(x[10:]))
    print('   without the 10 best',{s:o['without best 10'][s] for s in MAIN+('all',)})
    if rand_ok:
        dy=np.array([t['day'] for t in T]); me=np.array([money(t) for t in T]); o['random']={}
        for side in(True,False):
            X=rand(T,rr,300,same_side=side)
            for s,a,z in SP:
                m=(dy>=a)&(dy<=z)
                if s in MAIN+('all',): q=X[m].sum(0); o['random'][f'{s}|{"same side" if side else "any side"}']=dict(mean=round(q.mean()),p=round(float((1+(q>=me[m].sum()).sum())/301),3))
        print('   random entries',o['random'])
    o['eval']={}
    for s,a in(('2021-25',('2021','2025-12-31')),('2026',('2026','2026-12-31')),('all',('2021','2026-12-31'))):
        t=[x for x in T if a[0]<=x['day']<=a[1]]; o['eval'][s]=evals_span(t,a); 
    print('   Builder 50K, 1 MNQ',o['eval']); save('checks '+nm,o)
    with open(os.path.join(H,f'trades_{nm}.csv'),'w',newline='') as f:
        w=csv.writer(f); w.writerow(['day','in_et','out_et','side','entry','stop','exit','why','stop_pts','usd_1mnq_real_fills'])
        et=lambda x:pd.Timestamp(x,unit='s',tz='UTC').tz_convert('America/New_York').strftime('%Y-%m-%d %H:%M')
        for t in T: w.writerow([t['day'],et(t['entry_t']),et(t['exit_t']),'long' if t['dir']>0 else 'short',t['entry_px'],t['stop_px'],t['exit_px'],t['exit'],t['risk_pts'],round(money(t),2)])
def evals_span(t,a):
    D=data(); sv=D['days']; D['days']=[d for d in sv if a[0]<=d<=a[1]]
    try: return {'as tested':evals(t),'average removed':evals(t,edge=False)}
    finally: D['days']=sv
w=sys.argv[1]; D=data(); M,C,B5,B1=D['M'],D['C'],D['B5'],D['B1']
if w=='LITE': full('LITE',trades(M,C,B5,2.,TEXT),2.,trades(M,C,B5,2.,TEXT,late=1))
if w=='CORE': Q={**live_params(),**CORE}; full('CORE-LIT',eng(run(Q,'5m')),None,None,False)
if w=='LIT': Q=live_params(); full('LIT',eng(run(Q)),None,eng(run({**Q,'entry_delay':1})),False)
if w=='ES':
    b=load('ES','5m'); m=lit.Market(bars=b); c=lit.candidates(m,ref='cisd'); D['days']=[d for d,_,_ in m.days]; out={}
    for rr in(1.,1.5,2.,3.,None):
        T=trades(m,c,lit.bars_5m(m),rr,TEXT,maxrisk=50.); S={n:stat([t['day'] for t in T],[money(t,2,1,5.) for t in T],a,z) for n,a,z in SP}; out[str(rr)]=S; show(f'ES (MES, 2 ticks in / 1 out) LITE {rr}',S,('2025','26 Jan-Jun','26 Jul-Dec'))
    save('ES',out)
