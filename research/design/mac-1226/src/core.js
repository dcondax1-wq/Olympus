// The stage every idea plays on: a MacBook desktop, a clock, springs and a camera (phones see the work close up).
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x, mix=(a,b,k)=>a+(b-a)*k;
const spring=(t,r=.36,z=.84)=>{if(t<=0)return 0;const w=2*Math.PI/r,d=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*t)*(Math.cos(d*t)+z*w/d*Math.sin(d*t))};
const io=(t,a,b,r=.38,q=.34)=>spring(t-a,r)-spring(t-b,q,.95);
const ramp=(t,a,d)=>{const x=clamp((t-a)/d);return x*x*(3-2*x)};
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const NS=(()=>{const r=rng(7),g=Array.from({length:4096},()=>r());return(x,y=0)=>{const X=Math.floor(x),Y=Math.floor(y),u=x-X,v=y-Y,s=u*u*(3-2*u),q=v*v*(3-2*v),G=(a,b)=>g[(a*127+b*311)&4095];return mix(mix(G(X,Y),G(X+1,Y),s),mix(G(X,Y+1),G(X+1,Y+1),s),q)}})();
const el=(p,c,s,h,tag='div')=>{const e=document.createElement(tag);if(c)e.className=c;if(s)e.style.cssText=s;if(h!=null)e.innerHTML=h;p&&p.appendChild(e);e._={};return e};
const st=(e,o)=>{for(const k in o)if(e._[k]!==o[k]){e._[k]=o[k];e.style[k]=o[k]}};
const op=(e,o,x=0,y=0,s=1)=>st(e,{opacity:o<.004?0:+clamp(o).toFixed(3),transform:x||y||s!==1?`translate(${x.toFixed(2)}px,${y.toFixed(2)}px)${s!==1?` scale(${s.toFixed(4)})`:''}`:'none',visibility:o<.004?'hidden':'inherit'});
const tx=(e,s)=>{if(e._.tx!==s){e._.tx=s;e.textContent=s}};
const typed=(s,t,a,cps=26)=>{ // human rhythm, not a metronome
  let n=0,c=a;for(;n<s.length;n++){c+=(1/cps)*(.65+.8*NS(n*1.7,s.length))*(s[n]===' '?1.5:1);if(c>t)break}return s.slice(0,n)};
const words=(e,s)=>{e.innerHTML='';e.ws=s.split(/(?<= )/).map(w=>{const x=document.createElement('span');x.className='w';x.textContent=w;x._={};e.appendChild(x);return x})};
const say=(e,t,a,per=.045)=>{e.ws.forEach((w,i)=>{const k=spring(t-a-i*per,.42,.95);st(w,{opacity:+k.toFixed(2),transform:k>.995?'none':`translateY(${((1-k)*5).toFixed(1)}px)`})})};
const cv=(p,x,y,w,h,K,css='')=>{const c=el(p,'',`left:${x}px;top:${y}px;width:${w}px;height:${h}px;${css}`,null,'canvas');c.width=Math.round(w*K);c.height=Math.round(h*K);c.g=c.getContext('2d');c.K=K;c.W=w;c.H=h;return c};
// three marks, one per agent: ticks of a tape, a set square, a place on a map
const MARK=[`<path d="M3.5 5v8M8.5 2v13M13.5 7v5"/>`,`<path d="M2.5 14.5v-12h12M6.5 14.5h8v-8"/>`,`<circle cx="8.5" cy="8.5" r="6"/><path d="M8.5 5.5v6M5.5 8.5h6"/>`];
const COL=['#7cc8ff','#e6edf5','#b4a5ff'],NAME=['Trading desk','Builder','Business'];
const mark=(p,i,x,y,s=17,css='')=>el(p,'',`left:${x}px;top:${y}px;width:${s}px;height:${s}px;${css}`,`<svg style="position:absolute;inset:0" width="${s}" height="${s}" viewBox="0 0 17 17" fill="none" stroke="currentColor" stroke-width="1.2">${MARK[i]}</svg>`);
// one light: a hollow ring at rest, an arc that travels while working, a full point when done, pink when it needs him
const light=(p,i,x,y,r=5)=>{const R=r+3,e=el(p,'',`left:${x-R}px;top:${y-R}px;width:${2*R}px;height:${2*R}px`,`<svg style="position:absolute;inset:0" width="${2*R}" height="${2*R}" fill="none"><circle cx="${R}" cy="${R}" r="${r}" stroke="${COL[i]}" stroke-width="1" opacity=".42"/><circle cx="${R}" cy="${R}" r="${r}" stroke="${COL[i]}" stroke-width="1.5" stroke-dasharray="${r*1.9} 99" stroke-linecap="round"/><circle cx="${R}" cy="${R}" r="${r-2}" fill="${COL[i]}"/><circle cx="${R}" cy="${R}" r="${r-1}" fill="#ff74c4"/></svg>`);
  const c=[...e.querySelectorAll('circle')];c.forEach(q=>q._={});return(t,work,done,need)=>{st(c[1],{opacity:+work.toFixed(2),transformOrigin:`${R}px ${R}px`,transform:`rotate(${(t*300%360).toFixed(1)}deg)`});st(c[2],{opacity:+done.toFixed(2)});st(c[3],{opacity:+need.toFixed(2)})}};
// his voice: hairlines, one device pixel each
const voice=(c,t,a,b,col='#cfe9ff',n=0)=>{const g=c.g,K=c.K,W=c.width,H=c.height,s=Math.max(2,Math.round(3*K)),m=H/2;g.clearRect(0,0,W,H);g.fillStyle=col;const N=Math.floor(W/s),e=ramp(t,a,.25)*(1-ramp(t,b,.35));
  for(let i=0;i<N;i++){const u=i/N*2-1,env=Math.pow(1-u*u,1.6),syl=.25+.75*Math.pow(NS(t*5.2+n,3),1.4),v=Math.pow(NS(i*.55+t*3,t*9),1.7);const h=Math.max(1,Math.round((.03+env*syl*v*1.25*e)*H/2*.95));g.globalAlpha=(.22+.78*Math.min(1,h/(H*.16)))*(.35+.65*env);g.fillRect(i*s,Math.round(m-h),Math.max(1,Math.round(K*.75)),h*2)}g.globalAlpha=1};
const cursor=p=>{const e=el(p,'cur','',`<svg style="position:absolute;inset:0" width="18" height="24" viewBox="0 0 18 24"><path d="M1.2 1.2v17.2l4.2-3.9 2.7 6.4 3-1.3-2.7-6.2h5.7z" fill="#050607" stroke="#fff" stroke-width="1.2" stroke-linejoin="round"/></svg>`);
  return(t,keys,show=1)=>{let x=keys[0][1],y=keys[0][2],c=0;for(let i=1;i<keys.length;i++){const q=keys[i],k=spring(t-q[0],.62,.93);x=mix(x,q[1],k);y=mix(y,q[2],k);if(q[3])c+=spring(t-q[3],.1,.9)-spring(t-q[3]-.1,.2,.9)}op(e,show,x,y,1-.13*c)}};
// a fine price path on a floor of hairlines. mode 0 = the whole day, 1 = live
const series=(m)=>{const a=[];for(let i=0;i<=420;i++){const x=i/420;let y=m?.45+.28*(NS(x*5+9,2)-.5)+.2*(NS(x*17+4,5)-.5)+.1*(NS(x*60,8)-.5)+.22*x*x:.62-.5*Math.exp(-Math.pow((x-.27)/.12,2))+.3*(NS(x*7+2,1)-.5)+.12*(NS(x*24,3)-.5)+.05*(NS(x*90,4)-.5)+.2*x;a.push(clamp(y,.04,.97))}return a};
const chart=(c,m,o={})=>{const g=c.g,K=c.K,W=c.width,H=c.height,a=series(m),px=Math.max(1,Math.round(K/2)),D=o.deep??26,rx=W*.13,ry=H*.34,L=W*.03,R=W*.83;g.clearRect(0,0,W,H);
  const X=(u,d)=>L+(R-L)*u+rx*d,Y=(v,d)=>H*.95-ry*d-v*H*.56;g.lineWidth=px;
  for(let i=0;i<=42;i++){g.strokeStyle=`rgba(96,150,200,${i%7?.10:.2})`;g.beginPath();g.moveTo(X(i/42,0),Y(0,0));g.lineTo(X(i/42,1),Y(0,1));g.stroke()}
  for(let k=D;k>=0;k--){const d=Math.pow(k/D,.9),f=1-d;g.beginPath();a.forEach((v,i)=>{const u=i/420,q=v*(1-.55*d)+.16*d*NS(u*8+k*.21,k*.16+m*9);const x=X(u,d),y=Y(q,d);i?g.lineTo(x,y):g.moveTo(x,y)});
    g.save();g.lineTo(X(1,d),Y(0,d));g.lineTo(X(0,d),Y(0,d));g.closePath();g.fillStyle='rgba(0,1,3,.80)';g.fill();g.restore();
    g.beginPath();a.forEach((v,i)=>{const u=i/420,q=v*(1-.55*d)+.16*d*NS(u*8+k*.21,k*.16+m*9);const x=X(u,d),y=Y(q,d);i?g.lineTo(x,y):g.moveTo(x,y)});g.strokeStyle=k?`rgba(${mix(120,54,d)|0},${mix(196,112,d)|0},${mix(255,190,d)|0},${.12+.5*f*f})`:'#d8f0ff';g.lineWidth=k?px:Math.max(px,Math.round(K*.75));g.stroke();
    if(!k){for(let i=0;i<=420;i+=1){const x=Math.round(X(i/420,0)),y=Y(a[i],0),q=g.createLinearGradient(0,y,0,Y(0,0));q.addColorStop(0,`rgba(124,200,255,${i%4?.22:.55})`);q.addColorStop(1,'rgba(60,130,200,0)');g.fillStyle=q;g.fillRect(x,y,px,Y(0,0)-y)}}}
  const x=X(1,0),y=Y(a[420],0),q=g.createRadialGradient(x,y,0,x,y,26*K);q.addColorStop(0,'rgba(190,230,255,.55)');q.addColorStop(.2,'rgba(124,200,255,.16)');q.addColorStop(1,'rgba(124,200,255,0)');g.fillStyle=q;g.fillRect(x-26*K,y-26*K,52*K,52*K);g.fillStyle='#fff';g.beginPath();g.arc(x,y,2.2*K,0,7);g.fill();c.tip=[x/K,y/K]};
// calm desktop: contour lines of dark ground, lit from the left
const ground=c=>{const g=c.g,K=c.K,W=c.width,H=c.height,px=Math.max(1,Math.round(K/2));const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,'#0a0d12');q.addColorStop(.25,'#06080b');q.addColorStop(1,'#030405');g.fillStyle=q;g.fillRect(0,0,W,H);
  const N=70;for(let k=0;k<N;k++){const d=k/N,y0=H*(.5+.55*d*d+.02*d),A=H*(.05+.26*d);const y=u=>y0-A*Math.pow(NS(u*(5-3*d)+3.1+d*.4,d*5.5),2)*1.5;g.beginPath();g.moveTo(0,H);for(let i=0;i<=260;i++){g.lineTo(i/260*W,y(i/260))}g.lineTo(W,H);g.fillStyle='#040507';g.fill();
    for(let i=0;i<260;i++){const u=i/260,a=y(u),b=y(u+1/260),l=clamp((a-b)/H*170+.12);g.strokeStyle=`rgba(150,185,220,${(.04+.26*l)*(.35+.65*d)})`;g.lineWidth=px;g.beginPath();g.moveTo(u*W,a);g.lineTo((u+1/260)*W+.5,b);g.stroke()}}};
// his Olympus, open in a window (example content, no real prices)
const olympus=(p,K,x,y,w,h)=>{const W=el(p,'win',`left:${x}px;top:${y}px;width:${w}px;height:${h}px`),o={W};[16,36,56].forEach(q=>el(W,'tl',`left:${q}px`));
  el(W,'t0','left:0;right:0;top:11px;text-align:center;font-size:13px;color:#8d97a3','Olympus');
  el(W,'t0','left:32px;top:52px;font-size:15px;color:#a3adba','Trading');el(W,'t0','left:32px;top:74px;font-size:40px;line-height:48px;font-weight:600;letter-spacing:-.03em','The market is open');
  const sg=el(W,'',`left:${w-32-148}px;top:80px;width:148px;height:34px;border-radius:9px;box-shadow:0 0 0 var(--h) rgba(255,255,255,.18)`);o.seg=sg;o.pill=el(sg,'','left:3px;top:3px;width:71px;height:28px;border-radius:7px;background:#17202a;box-shadow:0 0 0 var(--h) rgba(124,200,255,.5)');
  o.day=el(sg,'t0','left:0;width:74px;top:7px;line-height:20px;text-align:center;font-size:14px','Day');o.live=el(sg,'t0','left:74px;width:74px;top:7px;line-height:20px;text-align:center;font-size:14px','Live');
  const ch=h-128-232;o.c0=cv(W,16,128,w-32,ch,K);chart(o.c0,0);o.c1=cv(W,16,128,w-32,ch,K,'opacity:0');
  const cw=(w-64-32)/3;const cards=[['Bots',[['ATLAS','Waited'],['Second bot','Paper'],['Placing trades','Off']]],['Today',[['8:30','News, stayed out'],['9:30','Open'],['4:00','Close']]],['Rules',[['Daily limit','Safe'],['Biggest size','Safe'],['News times','Two left']]]];
  cards.forEach((q,i)=>{const X=32+i*(cw+16),b=el(W,'',`left:${X}px;top:${h-212}px;width:${cw}px;height:182px;border-radius:12px;background:#080a0c`);el(b,'edge');el(b,'t0','left:20px;top:16px;font-size:18px;font-weight:600;letter-spacing:-.015em',q[0]);
    q[1].forEach((r,j)=>{if(j)el(b,'hr',`left:20px;right:20px;top:${54+j*40}px;opacity:.7`);el(b,'t0',`left:20px;top:${63+j*40}px;color:#a3adba;font-size:14px;line-height:22px`,r[0]);el(b,'t0',`right:20px;top:${63+j*40}px;font-size:14px;line-height:22px`,r[1])})});
  o.mode=(k)=>{if(k>0&&!o.c1.done){chart(o.c1,1);o.c1.done=1}st(o.c0,{opacity:1-k});st(o.c1,{opacity:k});st(o.pill,{transform:`translateX(${(71*k).toFixed(2)}px)`});st(o.day,{color:k<.5?'#fff':'#8d97a3'});st(o.live,{color:k<.5?'#8d97a3':'#fff'})};o.mode(0);const sh=el(W,'','inset:0;background:#010203;z-index:8;opacity:0');o.dim=k=>st(sh,{opacity:+k.toFixed(3)});return o};
const desktop=(S,K,time='10:24')=>{const c=cv(S,0,0,1512,982,Math.min(K,2));ground(c);const b=el(S,'bar','z-index:20');el(b,'','left:22px;font-weight:600','Olympus');['File','Edit','View','Window','Help'].forEach((n,i)=>el(b,'',`left:${[98,140,185,235,304][i]}px`,n));
  const r=el(b,'','right:18px;width:200px;height:33px');el(r,'','right:0;top:0',`Mon&nbsp; ${time}`);el(r,'','right:88px;top:11px;width:24px;height:11px',`<svg style="position:absolute;inset:0" width="26" height="11" fill="none"><rect x=".5" y=".5" width="21" height="10" rx="3" stroke="#aeb7c2"/><rect x="2" y="2" width="14" height="7" rx="1.5" fill="#dfe5ec"/><path d="M23.5 4v3" stroke="#aeb7c2" stroke-width="1.4"/></svg>`);
  el(r,'','right:124px;top:10px;width:17px;height:13px',`<svg style="position:absolute;inset:0" width="17" height="13" fill="none" stroke="#dfe5ec" stroke-width="1.4"><path d="M1 4.6a10.8 10.8 0 0 1 15 0M3.8 7.6a6.8 6.8 0 0 1 9.4 0M6.5 10.4a2.9 2.9 0 0 1 4 0"/></svg>`);return{bar:b,right:r,bg:c}};
const notch=S=>el(S,'notch','z-index:60');

const IDEAS=[];
function play(frame,idea,opt={}){ // mounts one idea in a frame and runs it while it is on screen
  let stage,api,K,sc=1,W,H,vis=false,t0=null,held=null,raf=0;const close=()=>W<760&&H>W*.7;
  function mount(){W=frame.clientWidth;H=frame.clientHeight;if(!W||!H)return;const dpr=Math.min(3,devicePixelRatio||1),fit=Math.min((W-(opt.flush?0:26))/1512,(H-(opt.flush?0:26))/982);sc=opt.flush&&Math.abs(W/1512-1)<.001&&Math.abs(H/982-1)<.001?1:fit;const hold=close()?idea.hold||2/3:sc;
    K=clamp(hold*dpr,1,3);frame.innerHTML='';stage=el(frame,'stage'+(sc===1&&opt.flush?' flush':''));stage.style.setProperty('--h',(1/(hold*dpr)*Math.max(1,Math.round(hold*dpr/2))).toFixed(4)+'px');el(stage,'lid');const s=el(stage,'screen');api=idea.mount(s,K,stage);stage.K=K;draw(held??0)}
  function cam(t){let z=sc,cx=756,cy=491;if(close()&&idea.cam){const wide=[sc,756,491];let c=wide;for(const q of idea.cam){const k=spring(t-q[0],q[4]||1.15,1-1e-6);if(k<=0)break;const n=q[1]?[q[1],q[2],q[3]]:wide;c=[Math.exp(mix(Math.log(c[0]),Math.log(n[0]),k)),mix(c[1],n[1],k),mix(c[2],n[2],k)]}[z,cx,cy]=c}
    let x=W/2-cx*z,y=H/2-cy*z;const w=1512*z,h=982*z;x=w>W?clamp(x,W-w,0):(W-w)/2;y=h>H?clamp(y,H-h,0):(H-h)/2;const d=devicePixelRatio||1;x=Math.round(x*d)/d;y=Math.round(y*d)/d;st(stage,{transform:z===1&&!x&&!y?'none':`translate(${x}px,${y}px) scale(${z.toFixed(5)})`})}
  function draw(t){cam(t);api(t)}
  function loop(n){raf=0;if(!vis)return;if(t0===null)t0=n;if(held===null)draw(((n-t0)/1000)%idea.dur);raf=requestAnimationFrame(loop)}
  mount();let rs;addEventListener('resize',()=>{if(frame.clientWidth===W&&Math.abs(frame.clientHeight-H)<90)return;clearTimeout(rs);rs=setTimeout(mount,160)});
  return{show(v){if(v===vis)return;vis=v;if(v){t0=null;if(!raf)raf=requestAnimationFrame(loop)}},seek(t){held=t;draw(t)},free(){held=null;t0=null},idea}}
