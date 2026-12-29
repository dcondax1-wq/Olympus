"""Second, separately written count of the Lucid Flex 25K row (numpy, other random numbers). Should agree with prop.json within noise."""
import json,numpy as np
T=json.load(open(__file__.replace('check.py','trades.json'))); r=np.random.default_rng(99)
for name,a in(('all','2021'),('2025-26','2025')):
    D=[v for d,v in T if d>=a]; m=np.mean([t[0] for v in D for t in v])
    for lab,cut in(('full',0),('half',m/2),('none',m)):
        W=[[(p-cut,min(lo,p-cut)) for p,lo,_ in v] for v in D]; paid=0; money=0; passed=0; n=6000
        for _ in range(n):
            idx=np.concatenate([np.arange(s,s+5) for s in r.integers(0,len(W)-5,51)])[:252]
            bal=25000.; floor=24000.; high=25000.; stage='test'; big=0; days=0; good=0; pays=0; since=0.; wait=0; blown=False
            for i in idx:
                if wait: wait-=1; continue
                start=bal; halted=False
                for p,lo in W[i]:
                    if halted: break
                    if bal+lo<=floor and bal+lo-start>-600: blown=True; break
                    if bal+lo-start<=-600:
                        bal=start-600; halted=True
                        if bal<=floor: blown=True
                        break
                    bal+=p
                if blown: break
                high=max(high,bal); floor=max(floor,min(25100.,high-1000)); g=bal-start
                if stage=='test':
                    days+=len(W[i])>0; big=max(big,g)
                    if bal>=26250 and days>=3 and big<=.4*(bal-25000): stage='paid'; passed+=1; bal=high=25000.; floor=24000.; wait=3
                else:
                    good+=g>=100; since+=g; ask=min(1000,.5*(bal-25000))
                    if good>=5 and since>0 and ask>=500:
                        bal-=ask; money+=.9*ask; pays+=1; paid+=pays==1; good=0; since=0.; floor=25100.
                        if pays==5: break
        print(name,lab,'pass',round(100*passed/n,1),'first payout',round(100*paid/n,1),'back per $',round(money/n/53,2))
