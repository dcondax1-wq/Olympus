"""Q2 (path after a trigger), Q3 (24 money cells), Q4 (8 gap cells). usage: python -I events.py <es dir> <mnq dir> <out.json>"""
import sys,json,numpy as np
ed,md,out=sys.argv[1:4]; T0=1794234600*10**9; T1=T0+int(6.5*3600e9); MS=10**6; S=10**9; rng=np.random.default_rng(3); BL=300*S
def load(d):
    p=np.load(d+'/p.npy',mmap_mode='r'); i=np.searchsorted(p[:,0],[T0-15.6*3600*S,T1+120*S]); p=np.array(p[i[0]:i[1]]); l=np.r_[p[1:,0]!=p[:-1,0],True]; p=p[l]; return p[:,0],p[:,1]*.25,p[:,2]*.25
Q={'ES':load(ed),'MNQ':load(md)}
def at(k,t): i=np.searchsorted(Q[k][0],t,side='right')-1; return Q[k][1][i],Q[k][2][i]
def mid(k,t): b,a=at(k,t); return (a+b)/2
def triggers(k,ticks,a,b):
    t,bid,ask=Q[k]; m=(bid+ask)/2; i=np.flatnonzero(np.diff(m)!=0)+1; i=i[(t[i]>=a)&(t[i]<b)]; d=(m[i]-mid(k,t[i]-100*MS))/.25; o=[]
    for s in (1,-1):
        last=-1<<62
        for x in t[i[d*s>=ticks-1e-9]].tolist():
            if x-last>=S: o.append((x,s)); last=x
    o=np.array(sorted(o)); return o[:,0],o[:,1]
def boot(v,t,B=1000):   # mean, 95% interval and two-sided p from whole 5-minute blocks
    ub,g=np.unique(t//BL,return_inverse=True); n=np.bincount(g); s=np.bincount(g,v); w=rng.multinomial(len(ub),np.ones(len(ub))/len(ub),B); r=(w@s)/(w@n); m=v.mean(); e=r.std(); z=m/e if e else 0
    from math import erfc
    return [round(float(m),4),round(float(np.quantile(r,.025)),4),round(float(np.quantile(r,.975)),4),float(erfc(abs(z)/2**.5))]
HZ=[('-100ms',-100*MS),('-10ms',-10*MS),('-1ms',-MS),('-100us',-100000),('-1us',-1000),('0',0),('10us',10000),('100us',100000),('300us',300000),('1ms',MS),('10ms',10*MS),('100ms',100*MS),('1s',S),('5s',5*S),('60s',60*S)]
SL={'RTH':(0,390),'0930-1000':(0,30),'1000-1530':(30,360),'1530-1600':(360,390)}; R={'Q2':{},'Q3':[],'Q4':[]}
def path(l,f,t,s):
    r={}
    for k,n in ((f,'follower_bp'),(l,'leader_bp')):
        b=mid(k,t-S); P=np.array([(mid(k,t+h)/b-1)*1e4*s for _,h in HZ]); r[n]={h[0]:round(float(x),3) for h,x in zip(HZ,P.mean(1))}
        if n[0]=='f':
            r['left_after_bp']={h:boot(P[-1]-P[[x[0] for x in HZ].index(h)],t)[:3] for h in ('0','1ms','100ms','1s','5s')}
            r['share_of_5s_move_done']={h[0]:round(float(x/P[-2].mean()),3) for h,x in zip(HZ,P.mean(1)) if h[0] in ('-1ms','-1us','0','100us','1ms','10ms','100ms','1s')}
    return r
for l,f,ks in (('ES','MNQ',(1,2,4)),('MNQ','ES',(4,7,15))):
    for k in ks:
        t,s=triggers(l,k,T0,T1); mn=(t-T0)/60/S
        for n,(a,b) in SL.items():
            m=(mn>=a)&(mn<b)
            if m.sum()>=20: R['Q2'][f'{l}>={k}ticks {n}']={'n':int(m.sum()),**path(l,f,t[m],s[m])}
    t,s=triggers(l,ks[1],T0-int(15.5*3600)*S,T0); R['Q2'][f'{l}>={ks[1]}ticks night']={'n':len(t),**path(l,f,t,s)}
def pnl(t,s,d,h):  # 1 MNQ, cross the spread both ways, $ before commission
    b0,a0=at('MNQ',t+d); b1,a1=at('MNQ',t+d+h); return 2*np.where(s>0,b1-a0,b0-a1), 2*s*((b1+a1)/2-(b0+a0)/2)
for k in (2,4):
    t,s=triggers('ES',k,T0,T1)
    for dn,d in (('1ms',MS),('100ms',100*MS),('1s',S),('5s',5*S)):
        for hn,h in (('1s',S),('5s',5*S),('60s',60*S)):
            v,g=pnl(t,s,d,h); x=boot(v-1.9,t); y=boot(g,t); R['Q3'].append({'k':k,'delay':dn,'hold':hn,'n':len(t),'gross_mid_$':y[0],'gross_ci':y[1:3],'gross_p':y[3],'net_$':x[0],'net_ci':x[1:3],'net_p':x[3],'net_$_extra_tick':round(x[0]-1.0,3),'win_rate_net':round(float((v>1.9).mean()),3)})
g=T0+np.arange(60*S,int(6.5*3600)*S-60*S,S); odd=((g-T0)//(1800*S))%2==0; lm=lambda k,t:np.log(mid(k,t))*1e4
for lb in (1,5):
    re=lm('ES',g)-lm('ES',g-lb*S); rm=lm('MNQ',g)-lm('MNQ',g-lb*S); be=(re[odd]*rm[odd]).sum()/(re[odd]**2).sum(); gap=be*re-rm
    for hn,h in (('100ms',100*MS),('1s',S),('5s',5*S),('60s',60*S)):
        y=lm('MNQ',g+h)-lm('MNQ',g); c=(gap[odd]*y[odd]).sum()/(gap[odd]**2).sum(); p=c*gap; e=~odd; r2=1-((y[e]-p[e])**2).sum()/(y[e]**2).sum(); th=np.quantile(abs(p[odd]),.95); m=e&(abs(p)>=th)&(p!=0)
        v,gm=pnl(g[m],np.sign(p[m]),100*MS,h); x=boot(v-1.9,g[m]); y2=boot(gm,g[m]); q=boot((p*y)[e],g[e])[3]
        R['Q4'].append({'lookback_s':lb,'ahead':hn,'beta':round(float(be),3),'slope':round(float(c),4),'oos_R2_%':round(100*float(r2),4),'p_forecast':q,'trades_top5pct':int(m.sum()),'gross_mid_$':y2[:3],'net_$':x[:3],'net_p':x[3]})
sp=[];b,a=at('MNQ',g); R['MNQ_spread_ticks_mean']=float((a-b).mean()/.25); b,a=at('ES',g); R['ES_spread_ticks_mean']=float((a-b).mean()/.25)
R['MNQ_1tick_1micro_$']=.5; json.dump(R,open(out,'w'),indent=1)
for k,v in R['Q2'].items(): print(k,json.dumps(v))
for k in ('Q3','Q4'):
    for v in R[k]: print(json.dumps(v))
print(R['MNQ_spread_ticks_mean'],R['ES_spread_ticks_mean'])
