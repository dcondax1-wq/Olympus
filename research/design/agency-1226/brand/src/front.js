const {chromium}=require('playwright'),fs=require('fs');const R=require('./logos.json'),B=require('./brands.json');
const V={main:{d:1,bg:'#04292E',sf:'#0A3E44',sk:'#032226',ink:'#F3FBFA',soft:'#A9C8C7',ln:'#17525A',ac:'#FF7A59',on:'#2A0E05',tx:'#FF9478'},
truck:{d:0,bg:'#FBE9E5',sf:'#fff',sk:'#F4D8D2',ink:'#12402F',soft:'#3E6354',ln:'#E8C6BF',ac:'#12402F',on:'#FFF3F0',tx:'#12402F'},
ladder:{d:0,bg:'#FFFFFF',sf:'#fff',sk:'#F3F1EF',ink:'#17130F',soft:'#57504A',ln:'#E2DED9',ac:'#FF6B1A',on:'#17130F',tx:'#B84200'},
ring:{d:1,bg:'#06123A',sf:'#0C1D55',sk:'#040C28',ink:'#FFFFFF',soft:'#AFC1F2',ln:'#1D3278',ac:'#2E66FF',on:'#fff',tx:'#A6ECFF'},
sign:{d:0,bg:'#EEF2F5',sf:'#fff',sk:'#E0E6EB',ink:'#14171C',soft:'#4B535E',ln:'#D2D9E0',ac:'#DB1C24',on:'#fff',tx:'#BE121A'},
shop:{d:0,bg:'#DDF6EA',sf:'#fff',sk:'#C8EDDC',ink:'#10333A',soft:'#3C5D61',ln:'#B0DDC9',ac:'#D13722',on:'#fff',tx:'#B02A17'},
hammer:{d:1,bg:'#0F1920',sf:'#1A2932',sk:'#0B1318',ink:'#E7EDF0',soft:'#A3B2BA',ln:'#2A3C47',ac:'#35C17C',on:'#07170F',tx:'#5BDB9B'},
mail:{d:0,bg:'#E4F2FB',sf:'#fff',sk:'#CFE6F5',ink:'#14306B',soft:'#445A88',ln:'#BCD8EA',ac:'#D92B30',on:'#fff',tx:'#B71D22'}};
(async()=>{const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const errs=[];const one=async(b,w,h,k,dpr)=>{const v=V[b.id],p=await br.newPage({viewport:{width:w,height:h},deviceScaleFactor:dpr,reducedMotion:'reduce'});p.on('pageerror',e=>errs.push(b.id+' '+e.message));
const f=fs.readFileSync(b.font).toString('base64');
await p.goto('http://127.0.0.1:8123/agency/launch/index.html?theme='+(v.d?'dark':'light'),{waitUntil:'load'});
await p.addStyleTag({content:`@font-face{font-family:BB;src:url(data:font/woff2;base64,${f}) format("woff2");font-weight:100 900}
:root,:root[data-theme]{--ag-bg:${v.bg};--ag-surface:${v.sf};--ag-sunk:${v.sk};--ag-ink:${v.ink};--ag-soft:${v.soft};--ag-faint:${v.soft};--ag-line:${v.ln};--ag-line-strong:${v.soft};--ag-accent:${v.ac};--ag-accent-press:${v.ac};--ag-on-accent:${v.on};--ag-accent-text:${v.tx};--ag-display:BB}
.brand .f,.brand .t{fill:${v.ink};color:${v.ink}}.brand .a{fill:${v.d||b.id!='truck'&&b.id!='ladder'?b.acc:v.ac};color:${b.acc}}.brand svg{height:${w<700?({truck:25,hammer:26,shop:28,ring:28}[b.id]||32):38}px;width:auto}
h1,h2,h3{font-weight:${b.wg||400}!important;letter-spacing:${{ladder:'0',sign:'.005em',truck:'-.01em',shop:'0'}[b.id]||'-.03em'}!important}
${{ring:'h1{font-size:'+(w<700?'34px':'60px')+'!important;line-height:1.1!important}',hammer:'h1{font-size:'+(w<700?'32px':'56px')+'!important;line-height:1.14!important}',ladder:'h1{font-size:'+(w<700?'54px':'100px')+'!important;line-height:.95!important}',sign:'h1{font-size:'+(w<700?'58px':'104px')+'!important;line-height:1.02!important}'}[b.id]||'h1{font-size:'+(w<700?'46px':'80px')+'!important;line-height:1.03!important}'}`});
await p.evaluate(([b,wide])=>{const a=document.querySelector('.brand');a.innerHTML=`<svg viewBox="${wide[0]}">${wide[1]}</svg>`;document.querySelector('#h1').textContent=b.h1;const w=document.createTreeWalker(document.body,4);let n;while(n=w.nextNode())if(n.data.includes('Your Studio'))n.data=n.data.replaceAll('Your Studio',b.name);dispatchEvent(new Event('resize'))},[b,R[b.id].wide]);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1800);const o=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);if(o[0]>o[1])errs.push(b.id+' wide '+o);
await p.screenshot({path:`front-${b.id}-${k}.png`});await p.close()};
const jobs=[];for(const b of B)jobs.push([b,390,844,'phone',2],[b,1440,900,'desk',1]);
await Promise.all([0,1,2].map(async()=>{let j;while(j=jobs.shift())await one(...j)}));console.log(errs);await br.close()})()
