from kget import get
import json
for s in('KXMVECROSSCATEGORY','KXMVESPORTSMULTIGAMEEXTENDED'):
    r=get('/series/'+s); x=r.get('series',r); print(s,{k:x.get(k) for k in('fee_type','fee_multiplier','title','category','contract_terms_url','_err')})
r=get('/series/fee_changes',show_historical='true'); c=r.get('series_fee_change_arr') or []; print(len(c),[x for x in c if 'MVE' in json.dumps(x)][:6])
