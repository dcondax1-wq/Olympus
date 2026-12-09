"""hcmaster 2026-12-09: the 18-variant exploration on the 2021-24 pick period ONLY (the honest count in DESIGN.md). Paper only.
    python -X utf8 research/hcmaster-2026-12-09/explore.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json  # noqa: F401
import numpy as np, common as M
from common import C
import run_anatomy as A
S=M.bar_sessions()
P=[s for s in S if '2021-10-18'<=s['date']<='2024-12-31']
sig=[]
for s in P:
    a=C.signal("HP",s)
    if a: sig.append((s,a))
def run(nm, fn):
    tr=[]
    for s,a in sig:
        t=fn(s,a)
        if t: tr.append(t)
    st=M.stats(tr,len(P)); print(f"{nm:28s} n{st['n']} pf{st['pf']} net{st['net']} R{st['mean_R']} win{st['win']} dd{st['max_dd']}")
    return tr
V=0
def var(nm,fn):
    global V; V+=1; return run(nm,fn)
var('base', lambda s,a: M.sim(s,12,a['dir'],a['stop']))
for tg in (1.0,1.5,3.0,None): var(f'tgt {tg}', lambda s,a,tg=tg: M.sim(s,12,a['dir'],a['stop'],tgt_r=tg))
for be in (1.0,1.5): var(f'be {be}', lambda s,a,be=be: M.sim(s,12,a['dir'],a['stop'],be_r=be))
for be in (1.0,1.5): var(f'be {be} notgt', lambda s,a,be=be: M.sim(s,12,a['dir'],a['stop'],tgt_r=None,be_r=be))
def st2(s,a):
    d=a['dir']; l,h=s['l'],s['h']
    stop=(l[6:12].min()-M.TICK) if d>0 else (h[6:12].max()+M.TICK)
    return M.sim(s,12,d,stop,risk_ref=None)
var('stop 10:00-10:25 swing', st2)
def mid(s,a):
    d=a['dir']; fh,fl=s['h'][:12].max(),s['l'][:12].min(); return M.sim(s,12,d,(fh+fl)/2 - d*M.TICK)
var('stop FH mid', mid)
def filt(key,lo=None,hi=None,**kw):
    def f(s,a):
        t=M.sim(s,12,a['dir'],a['stop']); x=A.features(s,t)[key]
        if x is None: return None
        if lo is not None and x<lo: return None
        if hi is not None and x>=hi: return None
        return M.sim(s,12,a['dir'],a['stop'],**kw)
    return f
var('close_loc>=0.5', filt('close_loc',0.5))
var('close_loc>=0.68', filt('close_loc',0.68))
var('fh_atr>=0.45', filt('fh_atr',0.45))
var('on_atr>=0.5', filt('on_atr',0.5))
var('move_fh>=0.3', filt('move_fh',0.3))
print('variants',V)
def combo(s,a):
    t=M.sim(s,12,a['dir'],a['stop']); f=A.features(s,t)
    if f['on_atr'] is None or f['on_atr']<0.5 or f['close_loc'] is None or f['close_loc']<2/3: return None
    return M.sim(s,12,a['dir'],a['stop'],be_r=1.0)
var('combo be1+on0.5+cl2/3',combo)
def c2(s,a):
    t=M.sim(s,12,a['dir'],a['stop']); f=A.features(s,t)
    if f['on_atr'] is None or f['on_atr']<0.5 : return None
    return M.sim(s,12,a['dir'],a['stop'],be_r=1.0)
var('be1+on0.5',c2)
print(V)
