"""Collect the public closing-imbalance posts (one a trading day) by jumping through the channel by id. Raw posts stay outside the repo.
python posts.py OUT.json FROM(YYYY-MM-DD) SECONDS   (resumable; about one request a second)"""
import re,sys,time,json,subprocess,html,os,datetime as D,zoneinfo
NY=zoneinfo.ZoneInfo('America/New_York'); out,frm,lim=sys.argv[1],sys.argv[2],float(sys.argv[3]); t0=time.time()
st=json.load(open(out)) if os.path.exists(out) else {'found':{},'none':{},'anchors':[]}
A=dict((int(i),t) for i,t in st['anchors'])
def page(b):
    s=subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0',f'https://t.me/s/financialjuice?before={b}'],capture_output=True,text=True).stdout; time.sleep(.8); r=[]
    for m in s.split('tgme_widget_message_wrap')[1:]:
        i=re.search(r'data-post="[^"/]+/(\d+)"',m); t=re.findall(r'<time datetime="([^"]+)"',m); x=re.search(r'js-message_text"[^>]*>(.*?)</div>',m,re.S)
        if i and t: r.append((int(i[1]),D.datetime.fromisoformat(t[-1]).timestamp(),html.unescape(re.sub(r'<[^>]+>',' ',x[1])).strip() if x else ''))
    for i,t,_ in r[:1]+r[-1:]: A[i]=t
    return r
if len(A)<2: page(154800); page(50000)
bars=set(x[:10] for x in open(sys.argv[4]).read().split()) if len(sys.argv)>4 else None
day=D.date(2026,12,24)
while str(day)>=frm and time.time()-t0<lim:
    k=str(day); 
    if day.weekday()<5 and (not bars or k in bars) and k not in st['found'] and k not in st['none']:
        T=D.datetime.combine(day,D.time(15,51,30),NY).timestamp(); hit=None; tried=0; acc=[]
        while tried<9:
            tried+=1; ks=sorted(A); lo=max([i for i in ks if A[i]<=T],default=ks[0]); hi=min([i for i in ks if A[i]>T],default=ks[-1])
            g=lo+(hi-lo)*(T-A[lo])/max(1,A[hi]-A[lo]) if hi!=lo else lo
            r=page(int(g)+(9 if tried<4 else 11))
            if not r: break
            acc+=r
            for i,t,x in r:
                if re.search(r'MOC\s+IMBALANCE',x,re.I) and re.search(r'NASDAQ\s*100\s*:',x,re.I) and abs(t-T)<1800: hit=(i,t,x)
            if hit: break
            if r[0][1]<=T-90 and r[-1][1]>=T+180: break
        ok=min((a[1] for a in acc),default=9e18)<=T and max((a[1] for a in acc),default=0)>=T
        if hit: st['found'][k]=hit
        elif ok: st['none'][k]=1
    day-=D.timedelta(1)
st['anchors']=sorted(A.items()); json.dump(st,open(out,'w')); print('at',day,'found',len(st['found']),'none',len(st['none']),f'{time.time()-t0:.0f}s')
