"""python3 account.py <combos> <legs> <first prices> <m> [start $] [first day] [last day]: a small account that answers parlay requests with offer = fair x (1+m). Money stays locked until the parlay closes.
Only the sampled 5-second windows are seen (2 minutes of every day), so the number of requests is not the limit; money is."""
import sys,json,datetime as dt,collections,random
from offer import *
def ts(x): return dt.datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
def run(F,start,cap=.10,per=1,seed=None,share=1.):
    """F: won tickets in time order (dicts with t, end, games, o, s, v). cap: most of the account one ticket may lock; per: open tickets that may share a game; share: how often a winning price really gets the bet"""
    rnd=random.Random(seed); cash=start; op=[]; n=0; hist={}; low=start; eq=start; peak=start; dd=0
    for f in F:
        for x in [x for x in op if x['end']<=f['t']]:
            cash+=x['back']; op.remove(x)
        lock=(1-f['o'])*f['v']; fee=FEE(f['o'])*f['v']
        if lock<1 or lock+fee>cap*eq or lock+fee>cash: continue
        if share<1 and rnd.random()>share: continue
        G=collections.Counter(g for x in op for g in x['games'])
        if any(G[g]>=per for g in f['games']): continue
        cash-=lock+fee; op.append(dict(f,back=(1-f['s'])*f['v'])); n+=1; eq+=(f['o']-f['s'])*f['v']-fee
        peak=max(peak,eq); dd=min(dd,eq-peak); hist[f['d']]=round(eq,2)
    return eq,n,dd,hist
if __name__=='__main__':
    cf,lf,ff,m=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]); start=float(sys.argv[5]) if len(sys.argv)>5 else 100.; a=int(sys.argv[6]) if len(sys.argv)>6 else 0; b=int(sys.argv[7]) if len(sys.argv)>7 else 99
    seen=set(); T={}
    for f in cf.split(','):
        for l in open(f):
            w=json.loads(l)
            for x in w['m']:
                if x[0] not in seen: seen.add(x[0]); T[x[0]]=(w['t'],ts(x[6]),[game(g) for g,_ in x[10]])
    R,_=load(cf,lf,ff); F=sorted([dict(f,t=T[f['tk']][0],end=T[f['tk']][1],games=T[f['tk']][2]) for f in fills(R,m) if a<=f['d']<=b],key=lambda f:f['t'])
    print(f'{len(F)} bets our price would win; days {a}-{b}')
    for cap in(.05,.10,.20):
        for sh in(1.,.25):
            E=[run(F,start,cap,1,s,sh) for s in range(1 if sh==1 else 20)]; e=sorted(x[0] for x in E); print(f"one ticket locks at most {cap*100:.0f}%, we get {sh*100:.0f}% of them: ${start:.0f} -> ${e[len(e)//2]:.2f} (worst {e[0]:.2f} best {e[-1]:.2f}), {sum(x[1] for x in E)/len(E):.0f} bets, deepest drop ${min(x[2] for x in E):.2f}")
