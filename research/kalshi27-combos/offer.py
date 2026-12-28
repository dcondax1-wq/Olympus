"""python3 offer.py <combos files,comma> <leg files,comma>: part 2 of PREREG.md. Would our own offer (legs' fair price x (1+m)) have made money on the bets it wins?"""
import sys,json,math,random,collections
FEE=lambda p:.035*p*(1-p)
def game(t):
    a=t.split('-'); return a[1] if len(a)>1 else t
def load(cf,lf,ff=None):
    """ff: first-price files (part 3): price and size of the first traded minute instead of the last trade"""
    Q={}; R=[]; C=collections.Counter(); FP={}
    for f in (ff.split(',') if ff else []):
        for l in open(f): FP.update(json.loads(l)['q'])
    for f in lf.split(','):
        for l in open(f): w=json.loads(l); Q[w['t']]=w['q']
    seen=set()
    for f in cf.split(','):
        for l in open(f):
            w=json.loads(l); q=Q.get(w['t'])
            if q is None: C['window without legs']+=1; continue
            for tk,p,s,v,oi,o,c,res,st,miss,legs in w['m']:
                if tk in seen: continue
                seen.add(tk)
                if not 2<=len(legs)<=6: continue
                C['2-6 legs']+=1
                if res not in('yes','no') and s in(None,''): C['open']+=1; continue
                if miss: C['misses allowed']+=1; continue
                p=float(p or 0); v=float(v); s=float(s) if s not in(None,'') else float(res=='yes')
                if len({game(a) for a,_ in legs})<len(legs): C['same game']+=1; continue
                fair=1.; ok=True
                for a,side in legs:
                    x=q.get(a)
                    if not x or x[0] is None or x[1] is None: ok=False; break
                    b,k=float(x[0]),float(x[1])
                    if k<=b or k-b>.10 or b<=0: ok=False; break
                    m=(b+k)/2; fair*=m if side=='yes' else 1-m
                if not ok: C['leg price missing or wide']+=1; continue
                if ff:
                    x=FP.get(tk)
                    if not x or not x[0]: C['no trade in the first 5 minutes']+=1; continue
                    p,v=float(x[0]),float(x[2])
                C['priced']+=1; R.append(dict(tk=tk,d=w['day'],p=p,s=s,v=v,n=len(legs),fair=fair,k=legs[0][0].split('-')[0],nfl=all(a.startswith('KXNFLGAME') for a,_ in legs)))
    return R,C
def fills(R,m):
    F=[]
    for r in R:
        if not .05<=r['p']<.4: continue
        o=math.ceil(r['fair']*(1+m)*1000-1e-9)/1000
        if o<=r['p']-.001+1e-9 and o<1: F.append(dict(r,o=o,g=o-r['s']-FEE(o),lock=(1-o)*r['v']))
    return F
def res(F): 
    b=sum(1-f['o'] for f in F); return sum(f['g'] for f in F)/b if b else 0.
def rng(F,B=1000):
    D=collections.defaultdict(lambda:[0.,0.])
    for f in F: D[f['d']][0]+=f['g']; D[f['d']][1]+=1-f['o']
    k=list(D.values()); rnd=random.Random(1); L=sorted((lambda z:sum(i[0] for i in z)/max(1e-9,sum(i[1] for i in z)))([rnd.choice(k) for _ in k]) for _ in range(B)); return L[int(.025*B)],L[int(.975*B)]
def row(n,F):
    if len(F)<30: print(f'{n:34s} n {len(F)} too few'); return
    e=[f for f in F if f['d']%2==0]; o=[f for f in F if f['d']%2]; a,b=rng(F); N=len(F)
    print(f"{n:34s} n {N:5d} our price {sum(f['o'] for f in F)/N:.3f} fair {sum(f['fair'] for f in F)/N:.3f} won by buyer {sum(f['s'] for f in F)/N:.3f} | per $1 locked {res(F):+.3f} ({a:+.3f}..{b:+.3f}) even {res(e):+.3f} odd {res(o):+.3f}")
if __name__=='__main__':
    R,C=load(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None); print(dict(C)); M=(.03,.05,.10,.15,.20)
    print('\nIs the fair price right? (every priced combo)')
    for a,b in((0,.02),(.02,.05),(.05,.1),(.1,.2),(.2,.4),(.4,1)):
        x=[r for r in R if a<=r['fair']<b]
        if x: print(f"fair {a:.2f}-{b:.2f} n {len(x):5d} fair {sum(r['fair'] for r in x)/len(x):.4f} came in {sum(r['s'] for r in x)/len(x):.4f} buyers paid {sum(r['p'] for r in x)/len(x):.4f}")
    for nm,flt in(('small, $25 or less locked',lambda f:f['lock']<=25),('all sizes',lambda f:True)):
        print('\n'+nm)
        for m in M: row(f'offer = fair +{m*100:.0f}%',[f for f in fills(R,m) if flt(f)])
