"""Checks asked for by z-skeptic, no new rules: (1) the 24 money cells with non-overlapping trades and 30-minute blocks, (2) who is first on trade prices.
usage: python -I robust.py <es dir> <mnq dir> <book.so> <out.json>"""
import sys,os,json,importlib.util as iu,numpy as np
ed,md,so,out=sys.argv[1:5]; H=os.path.dirname(os.path.abspath(__file__)); R={'cells':[]}
def load(n,argv):
    sys.argv=argv; s=iu.spec_from_file_location(n,H+f'/{n}.py'); m=iu.module_from_spec(s); s.loader.exec_module(m); return m
J=load('jump',['x',ed,md,so,out]); V=load('events',['x',ed,md,os.devnull]); V.BL=1800*V.S
for k in (2,4):
    t,s=V.triggers('ES',k,V.T0,V.T1); o=np.argsort(t); t,s=t[o],s[o]
    for dn,d in (('1ms',V.MS),('100ms',100*V.MS),('1s',V.S),('5s',5*V.S)):
        for hn,h in (('1s',V.S),('5s',5*V.S),('60s',60*V.S)):
            keep=[];free=0
            for i,x in enumerate(t.tolist()):
                if x+d>=free: keep.append(i); free=x+d+h
            v,g=V.pnl(t[keep],s[keep],d,h); a,b=V.boot(v-1.9,t[keep]),V.boot(g,t[keep]); R['cells'].append({'k':k,'delay':dn,'hold':hn,'n':len(keep),'gross_mid_$':b[0],'gross_p':b[3],'net_$':a[0],'net_ci95':a[1:3]})
def trades(d):
    t=np.load(d+'/b.npz')['t']; t=t[(t[:,0]>=J.T0-6*10**9)&(t[:,0]<J.T1+6*10**9)&(t[:,4]!=0)]; l=np.r_[t[1:,0]!=t[:-1,0],True]; t=t[l]; k=np.r_[True,np.diff(t[:,2])!=0]; return t[k,0],t[k,2]*1.
M,*n=J.mass(trades(ed),trades(md),J.T0,J.T1,78); R['RTH_trade_prices']=J.rep(M,n)
json.dump(R,open(out,'w'),indent=1)
if __name__=='__main__':
    for c in R['cells']: print(*c.values())
    print(json.dumps(R['RTH_trade_prices']))
