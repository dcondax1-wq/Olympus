import json,time,urllib.request,csv
from concurrent.futures import ThreadPoolExecutor
S="BTC DOGE SHIB PEPE BONK WIF FLOKI TURBO MOG POPCAT TRUMP PENGU FARTCOIN MOODENG PNUT GIGA SPX TOSHI DEGEN".split()
def one(s):
    out={};end=int(time.time())//86400*86400
    while end>1577836800:
        st=end-299*86400
        u="https://api.exchange.coinbase.com/products/%s-USD/candles?granularity=86400&start=%d&end=%d"%(s,st,end)
        for a in range(5):
            try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20));break
            except Exception as e: time.sleep(1.5*(a+1)); d=None
        if d is None: print(s,"FAILED",st); break
        if not d: break
        for t,l,h,o,c,v in d: out[t]=(o,h,l,c,v)
        end=st-86400
    today=int(time.time())//86400*86400
    json.dump(sorted([t,*r] for t,r in out.items() if t<today),open("d_%s.json"%s,"w")); return s,len(out)
with ThreadPoolExecutor(3) as ex: print(list(ex.map(one,S)))
b={r[0]:r for r in json.load(open("d_BTC.json"))}
print("coin  first-day  bought next open, held to now: coin x, btc x, from peak")
for s in S[1:]:
    d=json.load(open("d_%s.json"%s)); a=d[1]; e=d[-1]
    print(s,time.strftime("%F",time.gmtime(d[0][0])),len(d),round(e[4]/a[1],3),round(b[e[0]][4]/b[a[0]][1],3),round(e[4]/max(r[2] for r in d)-1,3))
