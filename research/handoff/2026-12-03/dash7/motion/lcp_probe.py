import json, sys, time
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dcondax1-wq.github.io/nq/v5.html"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
INIT = r"""(()=>{window.__l=[];new PerformanceObserver(l=>{for(const e of l.getEntries()){const n=e.element;window.__l.push({t:Math.round(e.startTime),size:e.size,url:(e.url||'').slice(-60),el:n?(n.tagName+(n.id?'#'+n.id:'')+(n.className&&typeof n.className=='string'?'.'+n.className.trim().split(/\s+/).slice(0,2).join('.'):'')+' in '+((n.closest&&n.closest('[id]'))||{}).id):'?',txt:n?(n.textContent||'').trim().slice(0,40):''})}}).observe({type:'largest-contentful-paint',buffered:true});})()"""
def one(ctx, label):
    pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    cdp.send("Network.enable"); cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": 10e6/8, "uploadThroughput": 3e6/8})
    pg.add_init_script(INIT)
    pg.goto(URL, wait_until="load", timeout=90000); pg.wait_for_timeout(5000)
    r = pg.evaluate("""(()=>{const n=performance.getEntriesByType('navigation')[0],p=Object.fromEntries(performance.getEntriesByType('paint').map(x=>[x.name,Math.round(x.startTime)]));
      const res=performance.getEntriesByType('resource').filter(x=>x.startTime<(window.__l.length?window.__l[window.__l.length-1].t:5000)).map(x=>[Math.round(x.startTime),Math.round(x.responseEnd),x.renderBlockingStatus||'',x.initiatorType,x.name.replace(location.origin,'').slice(0,70),Math.round((x.transferSize||0)/1024)]).sort((a,b)=>b[1]-a[1]).slice(0,14);
      return {ttfb:Math.round(n.responseStart),dcl:Math.round(n.domContentLoadedEventEnd),load:Math.round(n.loadEventEnd),paint:p,lcp:window.__l,blocking:performance.getEntriesByType('resource').filter(x=>x.renderBlockingStatus==='blocking').map(x=>[Math.round(x.responseEnd),x.name.replace(location.origin,'').slice(0,60)]),late:res,sw:!!navigator.serviceWorker&&!!navigator.serviceWorker.controller}})()""")
    print("==", label, json.dumps({k: r[k] for k in ("ttfb","dcl","load","paint","sw")}))
    for x in r["lcp"]: print("  LCP cand", x)
    print("  render-blocking (end ms, url):"); [print("   ", b) for b in sorted(r["blocking"], key=lambda x:-x[0])[:12]]
    print("  resources finishing last before LCP (start, end, blocking, type, url, KB):"); [print("   ", x) for x in r["late"][:10]]
    pg.close()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA)
    one(ctx, "COLD (first visit)")
    one(ctx, "WARM (same browser, SW + cache)")
    b.close()
