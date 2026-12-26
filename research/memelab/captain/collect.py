"""Captain's own sample: new Solana/Base/BSC pools from GeckoTerminal, then looked at again every ~15 min through DexScreener. Read only."""
import json,time,urllib.request,sys
END=time.time()+2*3600+600
UA={"User-Agent":"Mozilla/5.0","Accept":"application/json"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20) as r: return json.load(r)
    except Exception as e:
        print(int(time.time()),"ERR",u[:90],repr(e)[:100],flush=True)
        if "429" in repr(e): time.sleep(8)
        return None
def w(f,r):
    with open(f,"a") as h: h.write(json.dumps(r)+"\n")
fl=lambda x: float(x) if x not in (None,"") else None
seen={json.loads(l)["id"]:json.loads(l)["id"].split(":")[0] for l in open("pools.jsonl")}; lastlook=0
while time.time()<END:
    t0=time.time()
    if t0-lastlook>840:
        lastlook=t0; bych={}
        for i,c in seen.items(): bych.setdefault(c,[]).append(i)
        for c,ids in bych.items():
            for k in range(0,len(ids),30):
                b=ids[k:k+30]; d=get("https://api.dexscreener.com/latest/dex/pairs/%s/%s"%(c,",".join(x.split(":")[1] for x in b))); time.sleep(1.2)
                if d is None: continue
                got={p["pairAddress"].lower():p for p in (d.get("pairs") or [])}
                for i in b:
                    p=got.get(i.split(":")[1].lower())
                    w("looks.jsonl",dict(id=i,t=int(time.time()),found=bool(p),price=fl(p.get("priceUsd")) if p else None,liq=(p.get("liquidity") or {}).get("usd") if p else None,vol=(p.get("volume") or {}).get("h1") if p else None))
    for gn,dn in (("solana","solana"),("base","base"),("solana","solana"),("bsc","bsc")):
        d=get("https://api.geckoterminal.com/api/v2/networks/%s/new_pools?page=1"%gn); time.sleep(9)
        for p in (d or {}).get("data",[]):
            a=p["attributes"]; i=dn+":"+a["address"]
            if i in seen: continue
            seen[i]=dn
            w("pools.jsonl",dict(id=i,t=int(time.time()),name=a["name"],created=a["pool_created_at"],price=fl(a["base_token_price_usd"]),liq=fl(a["reserve_in_usd"]),dex=p["relationships"]["dex"]["data"]["id"]))
    print(int(time.time()),len(seen),flush=True)
    time.sleep(max(0,60-(time.time()-t0)))
