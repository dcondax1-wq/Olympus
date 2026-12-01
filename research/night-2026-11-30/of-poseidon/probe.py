import sys, os, datetime as dt
RN='/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night'
sys.path.insert(0, RN); sys.path.insert(0, RN+'/research/orderflow/monfix')
import run as M
from engine import of_paper as P
SRC='/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/ofv5/data/pc_days'
R=M.load(SRC); B,_,_=P._mods()
days=[d for d in sorted(R) if dt.date.fromisoformat(d).weekday()<5 and d not in M.SKIP and B.has_rth(B.Day(d,R[d]))]
rows,lv=M.rows_for(R,days,"after")
print(len(days), days[0], days[-1], len(rows))
import json
print(json.dumps(rows[0], default=str)[:1500])
print(set(r.get('lane') for r in rows))
tr,Rk,Uk=M.book(rows,'first','e5'); print(M.stats(tr,Rk,Uk,days))
tr,Rk,Uk=M.book(rows,'onepos','e5'); print(M.stats(tr,Rk,Uk,days))
