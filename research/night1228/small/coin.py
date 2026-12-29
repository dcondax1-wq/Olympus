"""PREREG A, crypto accounts: coin-flip bets (no edge), one a day, minus the firm's fee. numpy, 200,000 accounts each."""
import json,os
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); N=200000
# id, price, target, loss limit, daily limit, split, min payout, max payout per request, best-day cap in the test, min days, fee share of the bet
F_NQ,F_BTC=2*.000025/.005,2*.00055/.03   # Nasdaq perp 0.0025% a fill, 0.5% stop; Bitcoin 0.055% a fill, 3% stop
C=[('myfundedperps-elite-5k',43,500,250,150,.8,50,1e9,None,1,F_NQ),('myfundedperps-elite-5k-nodll',74,500,250,None,.8,50,1e9,None,1,F_NQ),
('hyrotrader-core-2.5k',9,250,125,75,.8,31.25,125,100,4,F_BTC),('hyrotrader-core-5k',19,500,250,150,.8,31.25,250,200,4,F_BTC),('hyrotrader-core-10k',39,1000,500,300,.8,31.25,500,400,4,F_BTC),
('vanta-5k-60',24.75,500,250,150,.6,1,1e9,None,1,F_NQ),('mffu-signature-5k',62.5,500,250,None,.8,100,1e9,None,1,.03),('topstep-5k',79,600,300,None,.8,125,1e9,None,1,.03)]
def run(c,b,seed=5):
    _,price,T,L,dl,sp,mn,mx,cap,md,f=c; r=np.random.default_rng(seed); x=np.zeros(N); ph=np.zeros(N,int); got=np.zeros(N); n=np.zeros(N,int); np_=np.zeros(N,int)
    for t in range(252):
        a=ph<2
        if not a.any(): break
        room=x+L; bet=np.minimum(b*L,room); w=r.random(N)<.5
        up=np.where(w,bet,-bet)-f*bet; up=np.where((ph==0)&w,np.minimum(up,T-x+.0),up)
        x=np.where(a,x+up,x); n+=a; dead=a&(x<=-L+1e-6+.02*L); ph[dead]=2
        p=(ph==0)&(x>=T-1e-6)&(n>=md); ph[p]=1; x[p]=0; 
        q=(ph==1)&~p&(x>=max(mn,.5*L)); y=np.minimum(x[q],mx); got[q]+=y*sp; x[q]-=y; np_[q]+=1
        if md==4: q5=(np_>=5); ph[q5&(ph==1)]=ph[q5&(ph==1)]
    passed=(got>0)|(ph==1); return dict(bet=round(b*L,2),pass_pct=None,first_payout_pct=round(100*(got>0).mean(),1),back_per_dollar=round(got.mean()/price,2),avg_back=round(got.mean(),2))
def passrate(c,b,seed=6):
    _,price,T,L,dl,sp,mn,mx,cap,md,f=c; r=np.random.default_rng(seed); x=np.zeros(N); st=np.zeros(N,int); d=np.zeros(N,int)
    for t in range(252):
        a=st==0; bet=np.minimum(b*L,x+L); w=r.random(N)<.5; up=np.where(w,np.minimum(bet,np.maximum(T-x,bet*.05)),-bet)-f*bet; x=np.where(a,x+up,x)
        st[a&(x<=-.98*L)]=2; p=(st==0)&(x>=T*.985)&(t+1>=md); st[p]=1; d[p]=t+1
    return round(100*(st==1).mean(),1),(int(np.median(d[st==1])) if (st==1).any() else None)
if __name__=='__main__':
    O={}
    for c in C:
        o=[]
        for b in (.2,.4,.5,1.):
            if c[4] and b*c[3]*(1+c[10])>c[4]: continue
            if c[8] and b*c[3]>c[8]: continue
            v=run(c,b); v['pass_pct'],v['days_med']=passrate(c,b); o.append(v)
        O[c[0]]=dict(price=c[1],best=max(o,key=lambda z:z['back_per_dollar']),sizes=o,paper_limit_no_cost=round(c[3]/(c[3]+c[2])*c[3]*c[5]/c[1],2)); print(c[0],O[c[0]]['best'],'ideal',O[c[0]]['paper_limit_no_cost'])
    json.dump(O,open(os.path.join(H,'coin.json'),'w'),indent=1)
