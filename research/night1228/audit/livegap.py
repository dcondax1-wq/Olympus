"""Part 3: every LIT backtest trade since live started (2026-10-19) against what the account did. No account numbers, 1 MNQ and R only."""
from common import *
T=[t for t in run(live_params()) if t['day']>='2026-10-19']; J=json.load(open(os.path.join(ROOT,'tools/web_public/trading/trades.json')))['trades']; G=json.load(open(os.path.join(ROOT,'research/livegap/daily.json')))
live={}
for r in J:
    if r.get('src')=='live' and r['bot']=='LIT': live.setdefault(r['day'],[]).append(r)
why={r['day']:x for r in G['rows'] if r['account']=='z50k' for x in r['diffs'] if x['kind'] in('MISSED','ONE_POSITION')}
out=[]; 
for t in T:
    L=live.get(t['day'],[]); hm=pd.Timestamp(t['entry_t'],unit='s',tz='UTC').tz_convert('America/New_York').strftime('%H:%M'); x=why.get(t['day'])
    row=dict(day=t['day'],time=hm,side='long' if t['dir']>0 else 'short',backtest_end=t['exit'],backtest_usd_1mnq=round(usd(t),1),backtest_r=round(usd(t)/2/t['risk_pts'],2),taken=bool(L),live_r=L[0]['r'] if L else None,entry_gap_pts=round((L[0]['e']+(276.75 if t['day']<'2026-12-11' else 0)-t['entry_px'])*t['dir'],2) if L else None,why='' if L else (x['kind']+': '+x['detail'][:90] if x else 'no row'))
    out.append(row); print(row)
mis=[r for r in out if not r['taken']]; tk=[r for r in out if r['taken']]
s=dict(backtest=len(out),taken=len(tk),missed=len(mis),backtest_usd=round(sum(r['backtest_usd_1mnq'] for r in out)),taken_usd=round(sum(r['backtest_usd_1mnq'] for r in tk)),missed_usd=round(sum(r['backtest_usd_1mnq'] for r in mis)),missed_winners=sum(r['backtest_r']>.1 for r in mis),avg_live_r=round(float(np.mean([r['live_r'] for r in tk])),2),avg_backtest_r_taken=round(float(np.mean([r['backtest_r'] for r in tk])),2),avg_r_all=round(float(np.mean([r['backtest_r'] for r in out])),2))
tot={}; led={}
for r in G['rows']:
    for x in r['diffs']:
        led.setdefault((r['account'],x['kind']),[]).append(x['usd'])
tr=[x['usd'] for r in G['rows'] for x in r['diffs'] if x['kind']=='MISSED' and 'TRADED' in x['detail']]; ms=[x['usd'] for r in G['rows'] for x in r['diffs'] if x['kind']=='MISSED']
s['ledger_missed']=dict(rows=len(ms),usd=round(sum(ms),2),really_traded=len(tr),really_traded_usd=round(sum(tr),2),true_missed=len(ms)-len(tr),true_missed_usd=round(sum(ms)-sum(tr),2),meaning='live minus backtest: a plus = the missed trades LOST that much, missing them saved it')
s['ledger']={f'{a}|{k}':[len(v),round(sum(v))] for (a,k),v in led.items()}
print(s); save('livegap',dict(summary=s,trades=out))
