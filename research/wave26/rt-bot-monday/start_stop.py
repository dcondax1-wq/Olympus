import sys,os; R=sys.argv[1]; sys.path.insert(0,R); os.chdir(R)
import contextlib, io, json
from tools import rehearse_monday as M
from tools.rehearse_monday import at
from engine import live as LV
for step in ("_start_accounts",):
  for when in ("before","after"):
    real=getattr(LV.LiveBot,step); hit=[]
    def w(self,*a,__r=real,**k):
        if when=="before" and hit==[]: hit.append(self.stop())
        x=__r(self,*a,**k)
        if when=="after" and hit==[]: hit.append(self.stop())
        return x
    d=M.Day("k",start=at(15,20),until=at(15,50)); arm=[False]
    def go(dd):
        dd.start_=None; setattr(LV.LiveBot,step,w)
        try: M.reboot(dd)
        finally: setattr(LV.LiveBot,step,real)
        arm.append((dd.bot.kill,dd.bot.running))
    d.faults=[M.F(at(15,25),M.die),M.F(at(15,26),go)]
    try: r=d.run(); print(step,when,"stop said",str(hit)[:120],"| after start: kill,running =",arm[-1],"| fills after:",{k:v["fills"] for k,v in r["rows"].items()},flush=True)
    except Exception as e: print(step,when,"stop said",str(hit)[:100],"EXC",repr(e)[:150],arm[-1],flush=True)
