"""Noise-area trades of research/noise27 (rule P, 4 ticks in / 2 out, $1.90) -> trades.json with open-loss and open-profit."""
import os,sys,json,re
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path[:0]=[os.path.join(ROOT,'research','noise27'),os.path.join(ROOT,'tools')]
import div_search as S
from run import days,pnl,P
B=days('NQ'); S._D['d']=B; W=S.run_na(P,B=B)
D={k:[] for k in range(14,len(B.days))}
for w in W: D[w['k']].append([round(pnl(w,4,2,2.,1.9),2),round(w['mae']*2-3.4,2),round(w['mfe']*2-3.4,2)])
json.dump([[B.days[k],D[k]] for k in sorted(D)],open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'trades.json'),'w'),separators=(',',':'))
p=[t[0] for v in D.values() for t in v]; print(len(p),round(sum(p)),len(D),B.days[14],B.days[-1])
