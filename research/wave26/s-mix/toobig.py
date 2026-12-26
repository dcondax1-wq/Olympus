"""s-mix: how many gap trades the two 25K accounts of way M6 could take (60 paths a market). Writes toobig.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = {}
import mix as Q, numpy as np, collections
Q.faster()
real=Q.T.Account.book; c=collections.Counter()
def spy(self,tr,q):
    c[(self.name,tr[0],'took' if q>0 else 'too big/none')]+=1; return real(self,tr,q)
Q.T.Account.book=spy
for s in ('2026H1','2026H2','2021-25'):
    d=Q.load(s); r=[e[5] for x in d for e in x if e[3]=='ibx']; R=[e[4][5] for x in d for e in x if e[3]=='ibx']; print(s,len(d),'ibx',len(r),'stop pts median',np.median(r),'share under 125:',np.mean(np.array(r)<125).round(2),'mean R',np.mean(R).round(3))
    c.clear(); rng=np.random.default_rng(26)
    for _ in range(60): Q.path(d,Q.T.R.block_indices(126,len(d),rng,5),'M6',False)
    OUT[s] = {n: round(100 * c[(n, "ibx", "took")] / max(1, c[(n, "ibx", "took")] + c[(n, "ibx", "too big/none")]), 1) for n in Q.IBX_ON}
json.dump(OUT, open(os.path.join(HERE, "toobig.json"), "w"), indent=1); print(OUT)
