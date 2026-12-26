import sim,time
t,s=sim.load(); L,n=sim.pools(t,s); print(n,len(t))
import numpy as np
for k in L:
    (p,T),w,h=L[k]; I=sim.paths(L[k],n)
    t0=time.time()
    cnt=0
    r=T[:,1]/T[:,0]
    a=r[:p[n[0]]].mean(); c=r[p[n[0]]:].mean()
    print(k,round(a,3),round(c,3),round(time.time()-t0,1))
    for pl in sim.PLANS:
        o=sim.go(pl,L[k],I); q=sim.summ(o); print('  ',pl,{x:q[x] for x in('usd_month','med_month','back_per_fee','evals_year','pass_pct','days_pass','first_pay_pct','losing_pct','hole_p90','payouts_year')})
    print(round(time.time()-t0,1))
