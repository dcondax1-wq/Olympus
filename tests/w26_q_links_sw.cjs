// Does the site worker give the newest numbers, and the saved copy fast on a bad signal? node tests/w26_q_links_sw.cjs tools/web_public/sw.js   (one browser, 60 s, under the lock)
const {chromium}=require('playwright'),http=require('http'),fs=require('fs');const sw=fs.readFileSync(process.argv[2]);let v=1,hang=0;
const srv=http.createServer((q,r)=>{const u=new URL(q.url,'http://x');const go=()=>{r.setHeader('Cache-Control','no-cache');
 if(u.pathname=='/sw.js'){r.setHeader('Content-Type','text/javascript');return r.end(sw)}
 if(u.pathname.endsWith('.html')||u.pathname.endsWith('/')){r.setHeader('Content-Type','text/html');return r.end(`<body><script>navigator.serviceWorker.register('/sw.js')</script><script src="kit.js"></script><p id=p>${v}</p>`)}
 if(u.pathname.endsWith('.js')){r.setHeader('Content-Type','text/javascript');return r.end('window.KIT='+v)}
 if(u.pathname.endsWith('.json')){r.setHeader('Content-Type','application/json');return r.end(JSON.stringify({v}))} r.statusCode=404;r.end()};hang&&!/sw/.test(u.pathname)?setTimeout(go,6000):go()}).listen(0,async()=>{const o='http://127.0.0.1:'+srv.address().port;
const b=await chromium.launch({args:['--no-sandbox']}),c=await b.newContext(),p=await c.newPage();const out={};
for(const d of ['renaissance','deepfield','nq']){v=1;const read=async()=>{const t=Date.now();const j=await p.evaluate(()=>fetch('state.json').then(r=>r.json()).then(x=>x.v,()=>'none'));return [await p.textContent('#p'),j,await p.evaluate('window.KIT'),Date.now()-t]};
await p.goto(o+`/${d}/a.html`);await p.evaluate('navigator.serviceWorker.ready');await p.waitForTimeout(400);await p.reload();await read();await p.waitForTimeout(400);
v=2;await p.goto(o+`/${d}/a.html`);out[d+' after an update [page,data,code]']=await read();await p.waitForTimeout(300);
hang=1;await p.goto(o+`/${d}/a.html`);out[d+' site hangs']=await read();hang=0;await p.waitForTimeout(6500);
await c.setOffline(true);await p.goto(o+`/${d}/a.html`);out[d+' offline']=await read();await c.setOffline(false)}
for(let i=0;i<5;i++)await p.evaluate((i)=>fetch('/renaissance/big.json?m='+i).then(r=>r.text()),i);await p.waitForTimeout(300);
out.copiesOfOneFile=await p.evaluate(async()=>{let n=0;for(const k of await caches.keys())for(const q of await (await caches.open(k)).keys())n+=/big\.json/.test(q.url);return n});
console.log(JSON.stringify(out,null,1));await b.close();process.exit()});
