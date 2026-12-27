"""Builds looks/index.html (all five) and looks/idea-N.html (one each), every file self-contained."""
import base64,pathlib,re
H=pathlib.Path(__file__).parent; F=H.parents[3]/'tools/web_public/deepfield/fonts'; O=H.parent/'looks'
b=lambda p:base64.b64encode(p.read_bytes()).decode(); r=lambda n:(H/n).read_text()
font=''.join(f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{b(F/f)}) format('woff2');font-weight:100 900;font-display:block}}" for n,f in(('Inter','inter-var.woff2'),('JBM','jbmono-var.woff2')))
room=f"const ROOM='data:image/webp;base64,{b(H/'room.webp')}';"
names=[re.search(r"name:'(.+?)',line:'(.+?)'",r(f'idea{i}.js')).groups() for i in range(1,6)]
def page(title,css,body,ids,boot):
    js='"use strict";'+r('core.js')+(r('objects.js') if 3 in ids else '')+(room if 5 in ids else '')+''.join(r(f'idea{i}.js') for i in ids)+boot
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="color-scheme" content="dark"><title>{title}</title><style>{font}{r("core.css")}{css}</style></head><body>{body}<script>(()=>{{{js}}})()</script></body></html>'
ready="Promise.all([document.fonts.load('500 20px Inter'),document.fonts.load('14px JBM')]).catch(()=>0).then(()=>{"
for i in range(1,6):
    (O/f'idea-{i}.html').write_text(page(names[i-1][0],'.frame{width:100vw;height:100vh;height:100svh}body{overflow:hidden}','<div class="frame"></div>',[i],ready+"const P=play(document.querySelector('.frame'),IDEAS[0],{flush:true});window.__p=[P];document.addEventListener('visibilitychange',()=>P.show(!document.hidden));P.show(true)});"))
body=''.join(f'<section aria-label="{n}"><header><h2>{n}</h2><p>{l}</p></header><div class="frame" role="img" aria-label="Moving preview: {n}"></div></section>' for n,l in names)
(O/'index.html').write_text(page('Five ideas for your Mac',r('page.css'),body,[1,2,3,4,5],ready+"""
const S=[...document.querySelectorAll('section')],P=S.map(()=>null);window.__p=P;const mk=i=>P[i]||(P[i]=play(S[i].querySelector('.frame'),IDEAS[i]));
const IO=new IntersectionObserver(es=>es.forEach(e=>{const i=S.indexOf(e.target);if(e.intersectionRatio>.05)mk(i);if(P[i])P[i].show(e.intersectionRatio>.35)}),{threshold:[0,.06,.36,.6]});S.forEach(s=>IO.observe(s));
addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){const i=Math.round(scrollY/innerHeight)+d;S[i]&&S[i].scrollIntoView({behavior:'smooth'})}});
});"""))
print(sum(f.stat().st_size for f in O.glob('*.html'))/1e6,'MB')
