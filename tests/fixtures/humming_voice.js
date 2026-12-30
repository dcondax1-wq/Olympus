// A stand-in for tools/web_public/jarvis/say-worker.js in browser tests: it hums instead of speaking (same messages, no voice engine, no download), so what is tested is
// say.js itself. It proves nothing about how the real voice sounds or how fast it is.
//   const { hum } = require('./fixtures/humming_voice.js'); await hum(context, { pace: 0.1, fail: false });      dead: it never gets ready, mute: it is ready and then never makes a sound, big: the big voice too
const worker = (o) => `const O=${JSON.stringify(o)};const said=new BroadcastChannel('humming');let what='',stopped=new Set(),chain=Promise.resolve();const zz=(ms)=>new Promise((k)=>setTimeout(k,ms));
self.onmessage=({data:d})=>{if(d.t==='stop'){stopped.add(d.id);return;}chain=chain.then(async()=>{
if(d.t==='load'){what=d.what;if(O.dead){return;}if(O.fail||(what==='big'&&!O.big)){postMessage({t:'fail',why:'test'});return;}for(let i=1;i<=4;i++){postMessage({t:'got',got:i*25,of:100});await zz(5);}postMessage({t:'ready',voice:d.voice,pace:O.pace});return;}
if(O.mute||stopped.delete(d.id))return;said.postMessage(d.text);const secs=Math.max(.5,d.text.length/15),n=Math.round(secs*24000);for(let a=0;a<n;a+=4800){if(stopped.has(d.id))break;const p=new Float32Array(Math.min(4800,n-a));for(let i=0;i<p.length;i++){const t=(a+i)/24000;p[i]=t>secs-.3?0:.3*Math.sin(6.283*150*t)*Math.abs(Math.sin(6.283*2*t));}postMessage({t:'pcm',id:d.id,pcm:p},[p.buffer]);await zz(200*O.pace);}
postMessage({t:'end',id:d.id,pace:O.pace,work:secs*O.pace*1000,secs});});};`;
/** every page of this browser context gets the humming voice; the real engine's files are refused, so it can never start. window.__said = every sentence it was given.
    The ready-made lines are left out too unless o.clips: then a test hears about every word */
async function hum(ctx, o) {
  await ctx.addInitScript(() => { window.__humming = true; window.__said = []; const b = new BroadcastChannel('humming'); b.onmessage = (e) => window.__said.push(e.data); });
  if (!(o && o.clips)) await ctx.route(/\/voices\/lines\.json/, (r) => r.fulfill({ contentType: 'application/json', body: '{}' }));
  await ctx.route(/\/voices\/.*\.(wasm|pdn|plx3)(\?|$)/, (r) => r.abort());
  await ctx.route(/\/jarvis\/say-worker\.js/, (r) => r.fulfill({ contentType: 'text/javascript', body: worker({ pace: 0.05, big: false, fail: false, ...o }) }));
}
module.exports = { hum, worker };
