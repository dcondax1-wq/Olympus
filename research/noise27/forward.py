"""Paper log of the published noise-area day trade on NEW days only (rule P of PREREG.md, 1 MNQ, fills 4 ticks worse in / 2 out). Frozen 2026-12-28. Paper only.

    python -X utf8 research/noise27/forward.py            # reads data/NQ_5m.csv, writes forward.json + FORWARD.md   (exit 2 = the rule's code was edited)
"""
import hashlib,inspect,json,os,sys,datetime as dt
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(H)); sys.path.insert(0,os.path.join(R,'tools'))
import div_search as S
START='2026-12-28'; KILL=-2700.; EXEC_N=20
P=dict(fam='NA',vm=1.0,start=(10,0),maxn=99,exit='trail',upd='check')
FROZEN='0fd8e2633977a44f01f9fe7e7b49f3a67e707d0b7d5615e3762ad6273a06d6b2'
def code():
    s=''.join(inspect.getsource(f) for f in(S.walk,S.na_levels,S.na_trail,S.run_na,S.Days.__init__,S.col_of))+json.dumps(P)+str((S.NB,S.TICK,S.PV,S.COMM))
    return hashlib.sha256(s.encode()).hexdigest()
def usd(w): return (w['pts']-.75-(.25 if w['exit']=='STOP' else 0))*2.-1.9
def main():
    h=code()
    if h!=FROZEN: print('BROKEN: the frozen rule was edited',h); return 2
    B=S.D(); W=[w for w in S.run_na(P,B=B) if B.days[w['k']]>=START]; hm=lambda j:f"{(570+5*j)//60:02d}:{(570+5*j)%60:02d}"
    T=[{'day':B.days[w['k']],'in':hm(w['j']+1),'out':hm(w['exit_j']),'side':'long' if w['dir']>0 else 'short','risk_usd':round(w['risk']*2),'usd':round(float(usd(w)),2)} for w in W]
    c=np.cumsum([t['usd'] for t in T]) if T else np.array([0.]); dd=float((c-np.maximum.accumulate(np.concatenate([[0.],c]))[1:]).min()) if T else 0.
    st='STOPPED (deeper than the worst of five years)' if dd<=KILL else 'RUNNING'
    # a fact file must not carry raw prices: times, sides and dollars only (public repo)
    J={'kind':'noise-area-forward','paper_only':True,'start':START,'through':B.days[-1],'sessions':sum(d>=START for d in B.days),'n':len(T),'wins':sum(t['usd']>0 for t in T),'net':round(float(sum(t['usd'] for t in T)),2),'drawdown':round(dd,2),'kill':KILL,'status':st,'trades':T}
    json.dump(J,open(os.path.join(H,'forward.json'),'w'),indent=1)
    open(os.path.join(H,'FORWARD.md'),'w').write(f"""# Noise-area day trade, paper log (1 MNQ, real-fill costs)

Counts from {START}. Data through {J['through']}. **{st}: {J['n']} trades, {J['wins']} won, {J['net']:+,.0f}$, deepest drop {dd:,.0f}$** (stop line {KILL:,.0f}$).
Five-year pace: about 5.5 trades a week, 32% won, about +$280 a month per MNQ. A year of trades can kill the rule; it cannot prove it.

| day | in | out | side | $ |
|---|---|---|---|---|
"""+''.join(f"| {t['day']} | {t['in']} | {t['out']} | {t['side']} | {t['usd']:+.2f} |\n" for t in T[-60:]))
    print(f"noise-area forward: {st}, through {J['through']}, {J['n']} trades, {J['net']:+.0f}$, drop {dd:.0f}$"); return 0
if __name__=='__main__': sys.exit(main())
