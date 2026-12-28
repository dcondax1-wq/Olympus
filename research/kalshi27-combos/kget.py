import json,time,random,urllib.request,urllib.error,urllib.parse
B='https://api.elections.kalshi.com/trade-api/v2'
GAP=0.35; last=[0.0]; N=[0,0]
def get(path,**q):
    """Public data, no key. Kalshi's speed limit is shared: on 'too many requests' wait and ask again."""
    url=B+path+('?'+urllib.parse.urlencode(q) if q else '')
    for i in range(40):
        w=last[0]+GAP-time.time()
        if w>0: time.sleep(w)
        last[0]=time.time(); N[0]+=1
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json'}),timeout=25))
        except urllib.error.HTTPError as e:
            if e.code==429: N[1]+=1; time.sleep(min(4,0.4+0.25*i)+random.random()*0.4); continue
            if e.code>=500: time.sleep(1+i*0.5); continue
            return {'_err':e.code,'_b':e.read()[:300].decode('utf8','replace')}
        except Exception: time.sleep(1.5)
    return {'_err':'retries'}
