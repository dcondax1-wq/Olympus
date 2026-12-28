"""python3 score.py <files...>: seller's result on Kalshi combos, cells and ranges as PREREG.md (day bootstrap, 13 cells)."""
import sys,json,random,collections
NON=('KXBTC','KXETH','KXSOL','KXXRP','KXDOGE','KXHIGH','KXLOW','KXINX','KXNASDAQ','KXFED','KXCPI','KXGDP','KXMENTION','KXRAIN','KXSNOW','KXGOLD','KXSILVER','KXWTI','KXTRUMP','KXELECTION','KXSENATE','KXHOUSE','KXPRES','KXSPOTIFY','KXBILLBOARD','KXOSCAR','KXGRAMMY','KXRT','KXNETFLIX','KXAAAGAS','KXU3','KXPAYROLLS')
def load(files):
    seen=set(); R=[]; C=collections.Counter()
    for f in files:
        for l in open(f):
            w=json.loads(l); C['windows']+=1; C['err']+=bool(w['err']); C['cut']+=bool(w['cut'])
            for tk,p,s,v,oi,o,c,res,st,miss,legs in w['m']:
                if tk in seen: continue
                seen.add(tk); C['traded']+=1
                if res not in('yes','no') and s in (None,''): C['open']+=1; continue
                p,v=float(p or 0),float(v); s=float(s) if s not in(None,'') else float(res=='yes')
                if not 0<p<1: C['no price']+=1; continue
                k=[a.split('-')[0] for a,_ in legs]; non=[any(x.startswith(n) for n in NON) for x in k]
                R.append((w['day'],p,s,v,len(legs),'other' if all(non) and non else 'mixed' if any(non) else 'sports',miss or 0,tk,o,c,k))
    return R,C
TAKER=lambda p:.07*p*(1-p)
MAKER=lambda p:.035*p*(1-p)   # what the seller of a combo pays since 2026-08-20 (half the buyer fee; combos of separate NFL games only: 0)
def agg(rows,fee=lambda p:0,mode='eq'):
    """profit of the seller per $1 locked up, per $1 the buyer staked"""
    a=b=c=0.
    for r in rows:
        p,s,v=r[1],r[2],r[3]; w=1 if mode=='eq' else v if mode=='usd' else min(v,50/p); g=(p-s-fee(p))*w; a+=g; b+=(1-p)*w; c+=p*w
    return (a/b if b else 0,a/c if c else 0,a)
def rng(rows,fee,mode,B=1000,q=(.025,.975,.005,.995)):
    D=collections.defaultdict(lambda:[0.,0.,0.])
    for r in rows:
        p,s,v=r[1],r[2],r[3]; w=1 if mode=='eq' else v if mode=='usd' else min(v,50/p); x=D[r[0]]; x[0]+=(p-s-fee(p))*w; x[1]+=(1-p)*w; x[2]+=p*w
    k=list(D.values()); rnd=random.Random(1); L=[];S=[]
    for _ in range(B):
        z=[rnd.choice(k) for _ in k]; g=sum(i[0] for i in z); L.append(g/max(1e-9,sum(i[1] for i in z))); S.append(g/max(1e-9,sum(i[2] for i in z)))
    L.sort();S.sort(); return [L[int(B*i)] for i in q],[S[int(B*i)] for i in q]
BANDS=[(0,.02),(.02,.05),(.05,.1),(.1,.2),(.2,.4),(.4,1)]
def cells(R):
    yield 'all',R
    for a,b in BANDS: yield f'{a*100:.0f}-{b*100:.0f}c',[r for r in R if a<=r[1]<b]
    for n,f in(('legs 2-3',lambda k:k<=3),('legs 4-6',lambda k:4<=k<=6),('legs 7+',lambda k:k>=7)): yield n,[r for r in R if f(r[4])]
    for n in('sports','mixed','other'): yield n,[r for r in R if r[5]==n]
if __name__=='__main__':
    R,C=load(sys.argv[1:]); print(dict(C)); print('legs kinds',collections.Counter(k for r in R for k in r[10]).most_common(45))
    for mode in('eq','cap','usd'):
        print(f'\n== weight {mode}: seller per $1 LOCKED (no fee / maker fee / taker fee), pick half, check half, range 95% after taker fee, 99% | buyer loses per $1 staked before fees (95%)')
        for n,x in cells(R):
            if len(x)<50: print(n,len(x),'too few'); continue
            e=[r for r in x if r[0]%2==0]; o=[r for r in x if r[0]%2]; l,s=rng(x,TAKER,mode); l0,s0=rng(x,lambda p:0,mode)
            print(f"{n:9s} n {len(x):6d} px {sum(r[1] for r in x)/len(x):.3f} won {sum(r[2] for r in x)/len(x):.3f} | {agg(x,mode=mode)[0]:+.3f} {agg(x,MAKER,mode)[0]:+.3f} {agg(x,TAKER,mode)[0]:+.3f} | pick {agg(e,TAKER,mode)[0]:+.3f} check {agg(o,TAKER,mode)[0]:+.3f} | {l[0]:+.3f}..{l[1]:+.3f} ({l[2]:+.3f}..{l[3]:+.3f}) | buyer {-agg(x,mode=mode)[1]*1:+.3f} ({-s0[1]:+.3f}..{-s0[0]:+.3f})")
