import json,base64,io,html
from PIL import Image
from brands import B
R=json.load(open('logos.json'));N=json.load(open('/home/user/Olympus/research/design/agency-1226/names.json'));by={x['name']:x for x in N['names']}
T="/home/user/Olympus/tools/web_public/agency/";e=html.escape
b64=lambda p:base64.b64encode(open(p,'rb').read()).decode()
def img(p,w,q):
    i=Image.open(p).convert('RGB');i=i.resize((w,round(i.height*w/i.width)),Image.LANCZOS);s=io.BytesIO();i.save(s,'WEBP',quality=q,method=6);return base64.b64encode(s.getvalue()).decode(),i.size
def svg(b,k,cls='',f=None,a=None,label=False):
    vb,body=R[b['id']][k];st=f' style="--f:{f};--a:{a}"' if f else ''
    return f'<svg class="{cls}" viewBox="{vb}"{st} '+(f'role="img" aria-label="{e(b["name"])} logo"' if label else 'aria-hidden="true"')+f'>{body}</svg>'
def van(b):
    vb,body=R[b['id']]['side'];x,y,w,h=map(float,vb.split());k=min(322/w,104/h);W=w*k;H=h*k;ox=72+(322-W)/2;oy=74+(104-H)/2
    dark=b['van']!='#FFFFFF' and b['van'] not in('#F3FBFA','#E7EDF0');ln='rgba(255,255,255,.22)' if dark else 'rgba(10,20,30,.2)'
    return f'''<svg class="van" viewBox="20 30 640 280" role="img" aria-label="A work van with the {e(b['name'])} logo on its side"><ellipse cx="342" cy="294" rx="306" ry="9" fill="#000" opacity=".2"/>
<path d="M40 262V68q0-24 24-24h366c42 0 62 12 82 42l42 60c46 5 84 18 89 52v64z" fill="{b['van']}"/><path d="M40 224h603v38H40z" fill="#000" opacity=".1"/><path d="M64 44h366c42 0 62 12 82 42l4 6c-18-26-42-38-86-38H62q-18 0-22 14 0-24 24-24z" fill="#fff" opacity=".28"/>
<path d="M444 74h28c18 1 28 9 38 25l29 47h-95z" fill="#1c2730"/><path d="M444 74h18l-14 72h-4z" fill="#fff" opacity=".12"/><path d="M500 88l36 56 14 2-38-60c-5-8-10-13-16-17z" fill="#33434f"/>
<path d="M430 58v190M430 146" stroke="{ln}" stroke-width="2" fill="none"/><path d="M540 148l8 40-10 26" stroke="{ln}" stroke-width="2" fill="none"/><rect x="446" y="166" width="26" height="6" rx="3" fill="{ln}"/>
<path d="M606 160c20 6 32 16 35 30h-24c-8 0-13-14-11-30z" fill="#f4fbff"/><rect x="38" y="120" width="8" height="46" rx="3" fill="#c3202a"/><path d="M34 250h616a6 6 0 0 1 0 14H34a6 6 0 0 1 0-14z" fill="#1c2329"/>
<g transform="translate({ox:.1f} {oy:.1f}) scale({k:.4f}) translate({-x} {-y})" style="--f:{b['vf']};--a:{b['va']}">{body}</g><text x="349" y="236" text-anchor="middle" fill="{b['vf']}" font-size="21" font-weight="650" font-family="{b['text']}">{b['dom']}.com</text>
{''.join(f'<path d="M{c-52} 264a52 52 0 0 1 104 0z" fill="#11161a"/><circle cx="{c}" cy="256" r="38" fill="#1b2126"/><circle cx="{c}" cy="256" r="22" fill="#aeb8bf"/><circle cx="{c}" cy="256" r="16" fill="#7d8991"/><circle cx="{c}" cy="256" r="6" fill="#dfe5e9"/>' for c in(142,556))}</svg>'''
secs=[];tiles=[];nav=[]
for b in B:
    n=by[b['name']];ph,ps=img(f"front-{b['id']}-phone.png",640,76);dk,ds=img(f"front-{b['id']}-desk.png",1200,76)
    used=''.join(f'<li>{e(u["who"])}. <a href="{e(u["source"])}" rel="noopener noreferrer">Source</a>. Risk: {e(u["risk"])}.</li>' for u in n['used_by']) or '<li>Nobody found in two searches.</li>'
    v=f'--bg:{b["bg"]};--fg:{b["fg"]};--acc:{b["acc"]};--on:{b["btnfg"]};--f:{b["fg"]};--a:{b["acc"]};--tf:\'{b["text"]}\''
    solid=b['fg'];
    pick=' <b class="mine">My pick</b>' if b['id']=='main' else ''
    tiles.append(f'<a class="tile" href="#{b["id"]}" style="{v}" aria-label="{e(b["name"])}, see the whole brand">{svg(b,"stack")}{pick}</a>')
    nav.append(f'<a href="#{b["id"]}" data-to="{b["id"]}" style="{v}" aria-label="{e(b["name"])}">{svg(b,"mark")}</a>')
    secs.append(f'''<section class="brand" id="{b['id']}" style="{v}" aria-labelledby="h-{b['id']}"><div class="in">
<div class="poster">{svg(b,'stack','big')}<div class="talk"><h2 id="h-{b['id']}" class="vh">{e(b['name'])}</h2><p class="tag">{e(b['tag'])}</p><p class="say">On the phone: “{e(b['say'])}”</p>
<button class="pick" type="button" data-n="{e(b['name'])}" data-d="{b['dom']}.com">Pick {e(b['name'])}</button><p class="msg" role="status"></p></div></div>
<figure class="vanbox">{van(b)}</figure>
<figure class="web"><img class="desk" src="data:image/webp;base64,{dk}" width="{ds[0]}" height="{ds[1]}" decoding="async" alt="The agency's front page on a computer under the name {e(b['name'])}"><img class="ph" src="data:image/webp;base64,{ph}" width="{ps[0]}" height="{ps[1]}" decoding="async" alt="The same front page on a phone"></figure>
<div class="cards"><div class="card a">{svg(b,'stack')}</div><div class="card b" style="--bg2:{b['van']};--f:{b['vf']};--a:{b['va']};color:{b['vf']}"><div><b>Your name</b><span>Websites for local shops</span></div><div class="ln"><span>(240) 555-0142</span><span>hello@{b['dom']}.com</span><span>{b['dom']}.com</span></div>{svg(b,'mark')}</div></div>
<div class="mail"><p>Thanks for your time today. The sample is in the link above.</p><div class="sig">{svg(b,'mark','',b['bg'] if b['id'] in('main','ring','hammer') else b['fg'],{'main':'#E8532F','ring':'#0A46F5','hammer':'#0E8A4F'}.get(b['id'],b['acc']))}<p><b>Your name</b><br>{e(b['name'])}<br>(240) 555-0142<br><span class="u">{b['dom']}.com</span></p></div></div>
<div class="small"><div class="one"><span class="w">{svg(b,'mark','s24','#000','#000')}{svg(b,'mark','s40','#000','#000')}{svg(b,'wide','wd','#000','#000')}</span><span class="k">{svg(b,'mark','s24','#fff','#fff')}{svg(b,'mark','s40','#fff','#fff')}{svg(b,'wide','wd','#fff','#fff')}</span></div>
<div class="spec">{svg(b,'spec')}<p>{b['face']} for headlines, {b['text']} for the rest</p><div class="sw">{''.join(f'<span style="background:{c}"></span>' for c in dict.fromkeys([b['bg'],b['fg'],b['acc']]))}</div><p>{', '.join(dict.fromkeys([b['bg'],b['fg'],b['acc']]))}</p></div></div>
<dl class="facts"><div><dt>Why it works</dt><dd>{e(n['why'])}</dd></div><div><dt>How it sounds</dt><dd>{e(n['phone'])}</dd></div><div><dt>{b['dom']}.com</dt><dd>Free on Dec 26, 11:37 PM ET.</dd></div><div><dt>Who has something close</dt><dd><ul>{used}</ul></dd></div></dl>
</div></section>''')
rest=''.join(f'<li><b>{e(n["name"])}</b><span class="sc">{n["score"]:.1f}</span><span class="v">{e(n["verdict"][0].upper()+n["verdict"][1:])}.</span></li>' for n in N['names'][8:])
drop=''.join(f'<li><b>{e(d["name"])}</b><span class="v">{e(d["why"])}. <a href="{e(d["source"])}" rel="noopener noreferrer">Source</a></span></li>' for d in N['dropped'])
css=open('page.css').read();js=open('page.js').read()
ff=''.join(f'@font-face{{font-family:"{n}";src:url(data:font/woff2;base64,{b64(T+"factory/fonts/"+p)}) format("woff2");font-weight:100 900;font-display:swap}}' for n,p in(("Figtree","figtree.woff2"),("Archivo","archivo.woff2"),("Hanken Grotesk","hanken-grotesk.woff2")))
page=f'''<!doctype html>
<html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Pick the agency's name</title><meta name="robots" content="noindex, nofollow"><meta name="theme-color" content="#000000">
<script>(function(){{var t=null;try{{t=localStorage.getItem('ren.theme')}}catch(e){{}}var m=/[?&]theme=(light|dark)/.exec(location.search);document.documentElement.dataset.theme=m?m[1]:t==='light'?'light':'dark'}})()</script>
<style>{ff}{css}</style></head><body>
<header class="top"><h1>Pick a name</h1><button id="theme" type="button">Light</button><p>Eight names, each worked out as a real brand. All eight .com addresses were free on Dec 26 at 11:37 PM ET. Tap one to see it on a van, a card, an email and the website.</p></header>
<main><nav class="wall" aria-label="The eight names">{''.join(tiles)}</nav>
{''.join(secs)}
<section class="plain"><h2>What it costs</h2><p class="lead">About $37 gets you started. Nothing has been bought or registered.</p>
<ul class="cost"><li><b>The .com address</b><span>$11 to $12 a year</span><p>Price seen Dec 17 for Cloudflare and Porkbun. <a href="https://costgoat.com/compare/domains/com" rel="noopener noreferrer">Source</a></p></li><li><b>Maryland trade name</b><span>$25 for 5 years</span><p>Lets you do business under the name. <a href="https://www.findlaw.com/smallbusiness/starting-a-business/how-to-file-a-dba-in-maryland-in-3-steps.html" rel="noopener noreferrer">Source</a></p></li><li><b>An LLC, if you want one</b><span>$100, then $300 a year</span><p>Not needed to pick a name. Ask a tax person first.</p></li><li><b>US trademark, later</b><span>$350</span><p>Once clients pay. <a href="https://www.uspto.gov/trademarks/basics/how-much-does-it-cost" rel="noopener noreferrer">Source</a></p></li></ul>
<h2>When you have picked</h2><ol><li>Tap Pick under the name and paste the copied line to Claude.</li><li>Type the name into the free <a href="https://egov.maryland.gov/businessexpress/entitysearch" rel="noopener noreferrer">Maryland business search</a>. If nobody has it, go on. This was not checked here, and neither was the trademark register.</li><li>Buy the .com the same day. A free address can be gone tomorrow.</li></ol>
<h2>The other 22</h2><p class="lead">All 22 addresses are free too. The number is my score out of 10.</p><ul class="rest">{rest}</ul>
<h2>Thrown out</h2><p class="lead">Somebody already works under these names, or very close ones.</p><ul class="rest">{drop}</ul></section></main>
<nav class="dock" aria-label="Jump to a name">{''.join(nav)}</nav><script>{js}</script></body></html>'''
open('/home/user/Olympus/research/design/agency-1226/brand/index.html','w').write(page);print(len(page)//1024,'KB')
