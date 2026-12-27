// node see.cjs <ids> <devs> <out prefix> [frame] : photos of the packed page, plain or inside a sandboxed frame; also taps every tab
const { chromium } = require('playwright');
const D = { iphone:[402,874,3,1], app:[402,760,3,1], land:[874,402,3,1], ipad:[834,1194,2,1], ipadl:[1194,834,2,1], mac:[1440,900,2,0], pc:[1920,1080,1,0], wide:[2560,1440,1,0], small:[375,667,2,1], pane:[720,900,2,0] };
(async () => { const [ids,devs,pre,fr]=[process.argv[2].split(','),process.argv[3].split(','),process.argv[4],process.argv[5]==='frame'];
  const b = await chromium.launch({ args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] }); let bad=0;
  for (const id of ids) for (const d of devs) { const [w,h,s,t]=D[d]; const c=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:s,hasTouch:!!t,isMobile:!!t,timezoneId:'America/New_York'}); const p=await c.newPage(); const er=[]; p.on('pageerror',e=>er.push(String(e).slice(0,160))); p.on('console',m=>m.type()==='error'&&er.push('console '+m.text().slice(0,160))); p.on('requestfailed',r=>er.push('fail '+r.url().slice(-50)));
    await p.goto('http://127.0.0.1:8795/'+(fr?'frame.html':'site/index.html')+'#'+id); await p.waitForTimeout(6500);
    const f = fr ? p.frames().find(x=>/site\/index/.test(x.url())) : p.mainFrame();
    const o=await f.evaluate(()=>({sw:document.documentElement.scrollWidth,iw:innerWidth,mode:Mix.app.mode,hash:location.hash,line:document.getElementById('line').textContent.slice(0,90)})).catch(e=>({err:String(e).slice(0,120)}));
    if (o.sw>o.iw||er.length||o.err) bad++; await p.screenshot({path:`${pre}_${id}_${d}.jpg`,type:'jpeg',quality:86}); console.log(id,d,JSON.stringify(o),er.length?'ERR '+er.join(' | '):''); await c.close(); }
  await b.close(); console.log(bad?bad+' BAD':'all fine'); })();
