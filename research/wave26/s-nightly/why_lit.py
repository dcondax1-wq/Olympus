"""s-nightly: why LIT trades less since Oct 16 (looked at after the RED; no rule change). Run from the repo root."""
import sys,json,collections; sys.path[:0]=['tools','.']; sys.dont_write_bytecode=True
import numpy as np
from engine import lit
from tools import prometheus_nightly as PN
lm=json.load(open('live_model.json',encoding='utf-8-sig')); P={**lit.DEFAULTS,**lm['lit']}
M=lit.Market(extra_boxes=P["extra_boxes"]); C=lit.candidates(M,ref=P["ref"]); B1=lit.bars_1m(M); B5=lit.bars_5m(M)
ref=PN.repo_json("research/runs/lit_live.json"); base=[d[0] for d in ref["days"]]
sess=base+[str(d) for d,s,e in M.days if str(d)>base[-1] and int(M.mod[e-1])>=P["flat_mod"]-5]
def n(PP):
    T=lit.run_x(M,C,PP,sess,B1=B1,B5=B5); a=[t for t in T if '2026-01-01'<=t['day']<='2026-10-16']; z=[t for t in T if t['day']>'2026-10-16']
    na=sum('2026-01-01'<=s<='2026-10-16' for s in sess); nz=sum(s>'2026-10-16' for s in sess)
    return round(40*len(a)/na,1), round(40*len(z)/nz,1), len(z)
print('live',n(P))
for nm,ch in {'max_stop 120':{'max_stop':120.0},'max_stop 200':{'max_stop':200.0},'min_rr 0.5':{'min_rr':0.5},'no 1m conf':{'cisd1m':None},'no 1m conf + stop 200':{'cisd1m':None,'max_stop':200.0},'stop 200 + rr .5':{'max_stop':200.0,'min_rr':0.5}}.items(): print(nm,n({**P,**ch}))
