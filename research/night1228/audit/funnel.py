"""Part 1: LIT's filters one by one. Counts per week, money after each step, money with each filter alone switched off."""
from common import *
P=live_params(); D=data(); M,C=D['M'],D['C']
nd={s:ndays(a,z) for s,a,z in SP}; per=lambda d:[s for s,a,z in SP if a<=d<=z]
# ---- (a) setups left after each step
steps=['setup (sweep + shift)','window 02:00-15:30','depth >= 0.5 ATR','displacement >= 0.8 ATR','inducement taken first','Monday rule','stop >= 8 pts','stop <= 80 pts','target >= 1.5R']
cnt={s:{k:0 for k in steps} for s,_,_ in SP}
O={**P,'depth':-1e9,'disp':-1e9,'idm_a':None}
for z in C:
    r=min(float(z['ref_d']),z['trig_c'])-(z['ext_d']-P['stop_buf']); sh=z['entry_d']-min(float(z['ref_d']),z['trig_c'])
    tv=lit.targets_x(M,z,P).get('vix'); ok=[True,lit.setup_ok(z,O),z['depth_atr']>=P['depth'],z['disp']>=P['disp'],lit.setup_ok(z,{**O,'window':[[0,1440]],'idm_a':P['idm_a']}),not lit.monday_block(M,z),r>=P['min_stop'],r<=P['max_stop'],bool(tv) and tv[0]+sh>=P['min_rr']*r]
    for k,o in zip(steps,ok):
        if not o: break
        for s in per(z['day']): cnt[s][k]+=1
print('setups a week after each step'); 
for k in steps: print(f"{k:28s}",' | '.join(f"{s} {cnt[s][k]/nd[s]*5:6.1f}" for s in ('2021-25','26 Jan-Jun','26 Jul-Oct16','26 Oct17-Dec')))
# filled at all (every surviving setup tried alone), then one a day
free=run({**P,'max_per_day':99}); N={s:sum(a<=t['day']<=z for t in free) for s,a,z in SP}; L=run(P); N1={s:sum(a<=t['day']<=z for t in L) for s,a,z in SP}
print('filled, no day limit        ',{s:round(N[s]/nd[s]*5,2) for s in N}); print('one a day = LIT              ',{s:round(N1[s]/nd[s]*5,2) for s in N1})
# ---- (b) money after each step, (c) each one off alone
OFF={'window':dict(window=[[0,1080]]),'depth':dict(depth=-1e9),'disp':dict(disp=-1e9),'idm':dict(idm_a=None),'monday':dict(monday=False),'min_stop':dict(min_stop=.5),'max_stop':dict(max_stop=1e9),
     'min_rr':dict(min_rr=0.),'cisd1m (small shift)':dict(cisd1m=None),'t_check (15 min)':dict(t_check=None),'be_r (breakeven)':dict(be_r=None),'max_rr (8R bank)':dict(max_rr=None),'one a day':dict(max_per_day=99)}
out={'counts_per_week':{s:{**{k:round(v/nd[s]*5,2) for k,v in cnt[s].items()},'filled':round(N[s]/nd[s]*5,2),'one a day':round(N1[s]/nd[s]*5,2)} for s in cnt},'cumulative':{},'off_alone':{},'runs':0}
order=['window','depth','disp','idm','monday','min_stop','max_stop','min_rr']
for tf in (None,'5m'):
    tag='1m in 2026' if tf is None else '5m everywhere'; print('\n==== execution:',tag)
    for i in range(len(order)+1):
        Q=dict(P); [Q.update(OFF[k]) for k in order[i:]]; T=run(Q,tf); S=table(T); out['cumulative'][f'{tag}|{i}|'+('none' if i==0 else '+'+order[i-1])]=S; out['runs']+=1
        show(('no filter' if i==0 else '+ '+order[i-1]),S)
    base=table(run(P,tf)); print('--- one filter off, change against live')
    for k,v in OFF.items():
        S=table(run({**P,**v},tf)); out['off_alone'][f'{tag}|{k}']=S; out['runs']+=1
        print(f"{k:24s}",' | '.join(f"{s}: trades {S[s]['n']-base[s]['n']:+d}, filter is worth {base[s]['net']-S[s]['net']:+,}$ (PF {S[s]['pf']}->{base[s]['pf']})" for s in MAIN))
save('funnel',out); print('runs',out['runs'])
