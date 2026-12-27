IDEAS.push({name:'One key',line:'Press one key, say what you want, and the right agent takes it.',dur:16.5,poster:4.55,cam:[[.7,2/3,756,491],[5.3,2/3,1211,491,1.2],[9.9,2/3,756,491,1.2],[14.9,0]],
mount(S,K){const D=desktop(S,K),O=olympus(S,K,146,92,1220,800);notch(S);const X0=476,WW=560,Y=506;
 const dim=el(S,'','inset:33px 0 0 0;z-index:30;background:radial-gradient(ellipse 700px 330px at 50% 50%,rgba(0,0,0,.95) 45%,rgba(0,0,0,.62) 100%)');
 const T=el(S,'','inset:0;z-index:40');const ask=el(T,'t0',`left:${X0}px;top:${Y-56}px;font-size:32px;line-height:40px;font-weight:500;letter-spacing:-.028em`);const car=el(T,'car',`top:${Y-54}px;height:36px;left:0`);
 const ln=el(T,'',`left:0;top:0;width:${WW}px;height:var(--h);transform-origin:0 0;background:#dff1ff;box-shadow:0 0 14px rgba(124,200,255,.55)`);
 const who=[0,1,2].map(i=>{const e=el(T,'',`left:${X0+[0,172,292][i]}px;top:${Y+20}px;height:20px;width:130px;color:${COL[i]}`);mark(e,i,0,1);el(e,'t0','left:26px;top:0;font-size:15px;line-height:20px;color:inherit',NAME[i]);return e});
 const res=el(T,'t0',`left:${X0}px;top:${Y-56}px;font-size:32px;line-height:40px;font-weight:500;letter-spacing:-.028em;width:600px`);words(res,'Done. It opens on Live now.');
 const sub=el(T,'t0',`left:${X0}px;top:${Y+20}px;font-size:16px;line-height:24px;color:#a3adba`,'Checked on your phone and your Mac.');
 const bt=[['Keep it','return',0],['Undo','esc',138]].map(b=>{const e=el(T,'',`left:${X0+b[2]}px;top:${Y+64}px;height:36px;width:${b[2]?96:126}px;border-radius:9px;${b[2]?'':'background:#e9f5ff;color:#04080c;'}box-shadow:0 0 0 var(--h) rgba(255,255,255,${b[2]?.22:0})`);el(e,'t0','left:14px;top:7px;font-size:15px;font-weight:500;line-height:22px',b[0]);el(e,'t0','right:12px;top:7px;font-size:12.5px;line-height:22px;opacity:.6',b[1]);return e});
 const ex=el(T,'ex t0',`left:${X0+WW-52}px;top:${Y+22}px`,'Example');
 const key=el(S,'',`left:706px;top:822px;width:100px;height:62px;border-radius:12px;z-index:41;background:linear-gradient(180deg,#14181d,#0a0c0f);box-shadow:0 0 0 var(--h) rgba(255,255,255,.3),inset 0 1px 0 rgba(255,255,255,.12),0 14px 30px #000`);el(key,'t0','left:0;right:0;top:19px;text-align:center;font-size:16px;line-height:24px','Space');
 const ring=el(S,'','left:1212px;top:0;height:33px;width:110px;z-index:45');const li=light(ring,1,8,16.5,5);const rt=el(ring,'t0 mono','left:24px;top:0;line-height:33px;font-size:12.5px;color:#dfe5ec');
 const fr=el(S,'','inset:0;z-index:28',`<svg style="position:absolute;inset:0" width="1512" height="982" fill="none" stroke="#e6edf5"><path d="M1178 164h164v50h-164z" pathLength="100" stroke-dasharray="100 100"/></svg>`).querySelector('path');fr.style.strokeWidth='calc(var(--h)*1.5)';fr._={};
 const Q='Make the chart open on Live';
 return t=>{const a=io(t,1.15,5.05,.4,.4),b=io(t,10,14.6,.44,.4),on=clamp(a+b);op(dim,on);
  const kp=spring(t-1.0,.12,.9)-spring(t-1.16,.25,.8);op(key,ramp(t,.35,.25)*(1-ramp(t,1.7,.25)),0,kp*4,1-.03*kp);
  // the line: draws from its middle, folds into the menu bar, comes back out
  const draw=t<9.5?spring(t-1.15,.5,.95):1,fold=t<9.5?spring(t-5,.62,.95):t<14?1-spring(t-9.95,.62,.92):spring(t-14.5,.62,.95);const w=mix(WW*draw,12,clamp(1-Math.pow(1-clamp(fold),1.9))),cx=mix(756,1220,fold),cy=mix(Y,16.5,fold)-Math.sin(Math.PI*clamp(fold))*30;
  st(ln,{transform:`translate(${(cx-w/2).toFixed(2)}px,${cy.toFixed(2)}px) scaleX(${(w/WW).toFixed(4)})`,opacity:+(ramp(t,1.1,.1)*(1-ramp(fold,.93,.06))).toFixed(2)});
  const s=typed(Q,t,1.85,19);tx(ask,s);const ao=1-ramp(t,4.95,.16);op(ask,ao);const wd=ask._.w===s?ask._.v:(ask._.w=s,ask._.v=ask.offsetWidth);op(car,t>1.62&&t<5?(s.length<Q.length&&s.length||t%1<.55?1:0):0,X0+wd+2,0);
  const pick=ramp(t,3.05,.25);who.forEach((e,i)=>op(e,ramp(t,1.5+i*.05,.2)*ao*(i===1?.55+.45*pick:mix(.7,.2,pick))));
  say(res,t,10.25);const ro=1-ramp(t,14.4,.16);op(res,t>10?ro:0);op(sub,ramp(t,10.7,.3)*ro);const pr=spring(t-14.1,.1,.9)-spring(t-14.22,.2,.9);bt.forEach((e,i)=>op(e,ramp(t,11+i*.08,.3)*ro,0,0,i?1:1-.04*pr));op(ex,ramp(t,1.9,.3)*ao+ramp(t,10.7,.3)*ro);
  const wk=io(t,5.55,9.9),dn=ramp(t,14.95,.2)*(1-ramp(t,16.1,.3));op(ring,clamp(wk+dn));li(t,t<9.95?1:0,dn,0);tx(rt,t<12?'Builder 0:0'+clamp(Math.floor(t-5.4),0,9):'Done');
  const f=ramp(t,6.1,1.1)*100;st(fr,{strokeDashoffset:(100-f).toFixed(2),opacity:+(ramp(t,6.1,.1)*(1-ramp(t,8.5,.4))).toFixed(2)});O.mode(clamp(spring(t-7.7,.5,.95)-ramp(t,16.1,.35)))}}});
