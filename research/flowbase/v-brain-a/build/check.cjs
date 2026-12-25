// node check.cjs   opens the page in a browser (needs playwright): taps three parts, goes back, opens it as a file, lists errors and any outside request
const {chromium}=require('playwright');const {spawn}=require('child_process');const R=require('path').join(__dirname,'..');
(async()=>{const s=spawn('python3',['-m','http.server','8931','-d',R],{stdio:'ignore'});await new Promise(r=>setTimeout(r,700));
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const c=await b.newContext({viewport:{width:402,height:874},deviceScaleFactor:1,hasTouch:true,isMobile:true});const p=await c.newPage();const bad=[];p.on('pageerror',e=>bad.push(e.message));p.on('request',q=>{if(!q.url().startsWith('http://localhost:8931')&&!q.url().startsWith('blob')&&!q.url().startsWith('data'))bad.push('net '+q.url())});
const t0=Date.now();await p.goto('http://localhost:8931/');await p.waitForFunction('window.V&&V.app&&V.S.frames>2',null,{timeout:30000});console.log('first picture',Date.now()-t0,'ms');await p.waitForTimeout(3000);
const pt=async id=>p.evaluate(id=>{const k=V.IDS.indexOf(id),m=V.mid[k],s=V.S.yaw>0?-1:1;const q=V.proj([m.c[0]*s,m.c[1],m.c[2]]);return [q[0],q[1]]},id);
for(const id of ['fills','mind','news']){const q=await pt(id);await p.touchscreen.tap(q[0],q[1]);await p.waitForTimeout(500);const h=await p.textContent('#part h2').catch(()=>'-');console.log('tap',id,q.map(Math.round),'->',await p.evaluate('V.app.at'),h);await p.waitForTimeout(500);await p.touchscreen.tap(200,80);await p.waitForTimeout(900);console.log(' out ->',await p.evaluate('V.app.at'));await p.waitForTimeout(2500);}
await p.touchscreen.tap(200,520);console.log('tap on the face ->',await p.evaluate('V.app.at'));
const f=await p.evaluate(()=>{const a=V.fr.ms.slice(-60).sort((x,y)=>x-y),j=V.fr.js.slice(-60).sort((x,y)=>x-y);return{frame_ms:a[30],js_ms:j[30],js_worst:j[58],scale:V.scale,px:V.px(),counts:V.counts}});console.log(JSON.stringify(f));
const p2=await c.newPage();p2.on('pageerror',e=>bad.push('file: '+e.message));await p2.goto('file://'+R+'/index.html');await p2.waitForFunction('window.V&&V.app',null,{timeout:20000}).then(()=>console.log('opens from a file: yes'),()=>console.log('opens from a file: NO'));
console.log('errors',bad);await b.close();s.kill();})();
