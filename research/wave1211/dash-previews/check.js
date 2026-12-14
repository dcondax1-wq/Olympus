// Render every design at 390x844, report text that is cut off, overlapping, or under 12px; save per-design shots + contact sheet.
const {chromium}=require('playwright');const path=require('path');const fs=require('fs');
const OUT=process.argv[2]; const SHOTS=process.argv[3];
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:390,height:844}});
const errs=[];p.on('pageerror',e=>errs.push(String(e)));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('file://'+path.resolve(OUT));await p.waitForTimeout(300);
const tabs=['home','trading','planner','agency','more'];const subs=['activity','bots','mffu','money','payouts','pc','decide','menu','jarvis'];
const report=[];const list=[];
for(const t of tabs){for(const s of (t==='more'?subs:[null])){
  await p.evaluate(()=>{document.querySelectorAll('style[data-h]').forEach(x=>x.remove())});await p.evaluate(t=>document.querySelector(`.tabbar button[data-t="${t}"]`).click(),t); if(s) await p.evaluate(s=>document.querySelector(`#sub button[data-s="${s}"]`).click(),s); await p.waitForTimeout(200);
  const n=await p.$$eval('.frame',f=>f.length);
  for(let i=0;i<n;i++){
    const r=await p.evaluate(i=>{const fr=document.querySelectorAll('.frame')[i];const root=fr.shadowRoot;const R=fr.getBoundingClientRect();
      const probs=[];const boxes=[];
      const walk=root.querySelectorAll('*');
      for(const el of walk){if(['STYLE','svg','SCRIPT'].includes(el.tagName)||el.closest('svg'))continue;
        const own=[...el.childNodes].filter(c=>c.nodeType===3&&c.textContent.trim());if(!own.length)continue;
        const cs=getComputedStyle(el);if(cs.visibility==='hidden'||+cs.opacity===0)continue;
        const fs=parseFloat(cs.fontSize);const txt=own.map(c=>c.textContent.trim()).join(' ').slice(0,40);
        if(fs<12)probs.push('small '+fs+'px: '+txt);
        for(const c of own){const rg=document.createRange();rg.selectNodeContents(c);for(const q of rg.getClientRects()){
          const x=q.left-R.left,y=q.top-R.top;
          if(x<-1||y<-1||x+q.width>391||y+q.height>845)probs.push('cut: '+txt+' @'+Math.round(x)+','+Math.round(y)+' w'+Math.round(q.width));
          boxes.push({x,y,w:q.width,h:q.height,t:txt,el});}}
        if(el.scrollWidth>el.clientWidth+2&&cs.overflow==='hidden')probs.push('clipped: '+txt);
      }
      for(let a=0;a<boxes.length;a++)for(let c=a+1;c<boxes.length;c++){const A=boxes[a],B=boxes[c];if(A.el===B.el||A.el.contains(B.el)||B.el.contains(A.el))continue;
        const ox=Math.min(A.x+A.w,B.x+B.w)-Math.max(A.x,B.x),oy=Math.min(A.y+A.h,B.y+B.h)-Math.max(A.y,B.y);
        if(ox>3&&oy>3)probs.push('overlap: "'+A.t+'" / "'+B.t+'"');}
      return [...new Set(probs)];},i);
    const lab=await p.evaluate(i=>{const s=document.querySelectorAll('.it')[i];return s.querySelector('.num').textContent+' '+s.querySelector('h2').textContent},i);
    const name=(s||t)+'-'+String(i+1).padStart(2,'0');
    await p.addStyleTag({content:'.top,.tabbar{visibility:hidden!important}'});const fr=(await p.$$('.frame'))[i];await fr.screenshot({path:SHOTS+'/'+name+'.png'});
    list.push({name,lab:(s||t)+' '+lab});
    if(r.length)report.push(name+' ('+lab+'):\n  '+r.join('\n  '));
  }}}
fs.writeFileSync(SHOTS+'/list.json',JSON.stringify(list));
console.log(report.join('\n')||'no problems');console.log('errors:',errs.join('\n')||'none');await b.close();})();
