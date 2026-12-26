import json,os
r=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"results.json")));w,b=r["weather"],r["broad"]
s=lambda v:f"n{v.get('n')} d{v.get('days')} won{v.get('won')} px{v.get('price')} roi{v.get('roi')} t{v.get('t')} ci{v.get('ci95')}"
print({k:w[k] for k in("markets","events","series","settlement_vs_nws","sets","maker_fill_rate","maker_touch_bound")});print(json.dumps(w["brier"]))
for k,v in w["rules"].items():print(k,"\n   all",s(v["all"]),"\n   pick",s(v["pick"]),"\n   chk",s(v["check"]))
for F,n in((w,"weather"),(b,"broad")):
  for f in("taker_cells","maker_cells"):
    x=F[f];print("==",n,f,{k:v for k,v in x.items() if k!="cells"})
    for c in x["cells"][:7]:print("  ",c["cell"],"|",s(c["pick"]),"| CHECK",s(c["check"]))
print(b["markets"],b["by_category"],b["ladder"],b["maker_fill_rate"])
for k,v in b["pooled"].items():
  if "all prices" in k or "| all |" in k:print(k,"|",s(v["pick"]),"| CHECK",s(v["check"]))
