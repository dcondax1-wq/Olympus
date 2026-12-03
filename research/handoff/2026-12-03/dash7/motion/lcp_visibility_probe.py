import sys, tempfile, json, os
sys.path.insert(0, 'tests')
import test_dash_v6_budget as B
from playwright.sync_api import sync_playwright
bdir = tempfile.mkdtemp(); B.ROOTWEB[0] = B.base_tree('origin/pc', bdir)
B.BASE_FILES.update(B.git("ls-tree", "-r", "--name-only", "origin/pc", "--", B.NQREL).splitlines())
tmp = tempfile.mkdtemp(); B.overlay_heads(tmp)
home = json.load(open(os.path.join(B.ROOTWEB[0], 'nq', 'fixture.json')))['home']
srv, base = B.serve(tmp)
with sync_playwright() as pw:
    b = pw.chromium.launch(); c = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=B.UA); pg = c.new_page()
    cdp = c.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 40, 'downloadThroughput': 10e6/8, 'uploadThroughput': 3e6/8})
    pg.route("**/*", lambda r: r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base) else (r.fulfill(status=200, body=json.dumps(home), content_type="application/json") if r.request.url.split("?")[0].endswith("/home.json") else r.continue_()))
    pg.add_init_script("""window.__lc=[];new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lc.push([Math.round(e.startTime),Math.round(e.renderTime||0),Math.round(e.loadTime||0),e.size,e.element?(e.element.className||e.element.tagName)+'':'?'])}).observe({type:'largest-contentful-paint',buffered:true});window.__dp=[];(function w(){const i=document.querySelector('img.xc-po-img');let st='no-img';if(i){const hid=[];let a=i;while(a&&a.nodeType===1){const c=getComputedStyle(a);if(c.opacity!=='1'||c.visibility!=='visible'||c.display==='none'||(c.contentVisibility&&c.contentVisibility!=='visible'))hid.push((a.id||String(a.className).slice(0,24)||a.tagName)+':op'+c.opacity+(c.display==='none'?':none':'')+(c.visibility!=='visible'?':'+c.visibility:'')+(c.contentVisibility&&c.contentVisibility!=='visible'?':cv-'+c.contentVisibility:''));a=a.parentElement;}st=hid.join(' > ')||'visible';}window.__dp.push([Math.round(performance.now()),st]);if(performance.now()<4000)requestAnimationFrame(w);else setTimeout(w,200);})();window.__sh=[];new PerformanceObserver(l=>{for(const e of l.getEntries())window.__sh.push([Math.round(performance.now()),+e.value.toFixed(3),e.hadRecentInput,(e.sources||[]).map(s=>{const n=s.node;return (n&&(n.id||String(n.className).slice(0,30)||n.nodeName))+' '+JSON.stringify([s.previousRect.x,s.previousRect.y,s.previousRect.width,s.previousRect.height,"->",s.currentRect.x,s.currentRect.y,s.currentRect.width,s.currentRect.height].map(v=>typeof v==="number"?Math.round(v):v))}).join(' | ')])}).observe({type:'layout-shift',buffered:true});""")
    pg.goto(base + '/nq/v5.html', wait_until='load'); pg.wait_for_timeout(5000)
    print('LCP', pg.evaluate('__lc'))
    dp = pg.evaluate('__dp'); last=None
    for x in dp:
        if x[1] != last: print('poster', x); last = x[1]
    import sys as _s; _s.exit(0)
    n0 = len(pg.evaluate('__sh'))
    pg.click('.nqf-bar [data-tab=perf]')
    J = "(()=>{const p=document.querySelector('[data-nqf-panel=perf]');const out=[];let n=p.firstElementChild;while(n){if(n.id==='nqx-perf')break;out.push((n.id||n.className.slice(0,25))+':'+n.offsetHeight);n=n.nextElementSibling;}return out.join(' ')})()"
    for t in [0,1,2,3,8,12]:
        pg.wait_for_timeout(300 if t else 50)
        print(t, pg.evaluate(J))
    for x in pg.evaluate('__sh')[n0:]: print(x)
    b.close()
srv.shutdown()
