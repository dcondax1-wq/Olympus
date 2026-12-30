"""A made-up customer walks through a finished site in an empty browser: lands, looks for a service, fills in the form, reads the answer; then the inbox and the follow-up task are checked behind it.
Everything runs on a private address of this computer. The real address of the form is never touched, and the request lands in the test inbox. Tests: tests/catalog/test_big.py (X16)."""
import html as H, json, pathlib, re, secrets, threading, time
from agency.os import studio
from . import store
from .tools import Refused, tool
from .tools_launch import run_page
from .tools_sales import chrome
from .tools_sites import AG, T, n_, out, site as site_

STEPS = ["land", "service", "form", "send"]; NAMES = {"land": "The page opens", "service": "The service is found", "form": "The form is filled in", "send": "The answer after sending", "inbox": "The request is in the inbox", "task": "The follow-up task is there"}
DRIVE = """<script>addEventListener('load',function(){var Q=new URLSearchParams(location.search),stop=+Q.get('stop')||9,W=(Q.get('want')||'').toLowerCase(),D=document,L=[],say=function(k,ok,t){L.push({k:k,ok:!!ok,t:(t||'').replace(/\\s+/g,' ').trim().slice(0,240)});D.documentElement.setAttribute('data-walk',encodeURIComponent(JSON.stringify(L)))};
function end(){}var h=D.querySelector('h1');say('land',h&&h.offsetHeight,h?h.textContent:'no headline');if(stop<2)return end();
var up=0;function to(x){var r=x.getBoundingClientRect();up=Math.max(0,up+r.top+r.height/2-innerHeight/2);D.body.style.marginTop=-up+'px'}/* the page moves, nothing scrolls: a picture taken right after a scroll came out empty on a Mac */
var all=[].slice.call(D.querySelectorAll('main h2,main h3,main li,main p')).filter(function(e){return e.offsetHeight&&W&&e.textContent.toLowerCase().indexOf(W)>=0}),e=all[0];if(e)to(e);say('service',e,e?e.innerText:'nothing on the page says \\u201c'+W+'\\u201d');if(stop<3||!e)return end();
var f=D.querySelector('form'),b=f&&f.querySelector('button.btn,button[type=submit],button');if(!f||!b){say('form',0,'the page has no form');return end()}
[].forEach.call(f.elements,function(i){if(!i.name||i.type==='hidden')return;if(i.tagName==='SELECT'){var o=[].find.call(i.options,function(o){return o.value});if(o)i.value=o.value}else if(i.type==='checkbox'||i.type==='radio'){i.checked=true}else i.value={name:'Test Customer',email:'test@visitor.example',phone:'503 555 0142'}[i.name]||(i.type==='date'?new Date(Date.now()+864e5).toISOString().slice(0,10):i.type==='number'?'1':Q.get('note'))});
if(!f.querySelector('[name=message],textarea'))say('note',1,'no message field');to(b);say('form',1,[].filter.call(f.elements,function(i){return i.name}).length+' fields');if(stop<4)return end();b.click();var n=0,t=setInterval(function(){var ok=D.querySelector('.thanks'),bad=D.querySelector('.state.bad'),inv=D.querySelector('[aria-invalid=true]');if(ok||bad||inv||++n>40){clearInterval(t);to(ok||bad||f);say('send',ok,ok?ok.textContent:bad?bad.textContent:inv?'the form refuses '+inv.name:'nothing happens after the button')}},100)})</script>"""


def staging(doc, s, fault=""):
    """a private address that answers like the real host would -> (server, url, what arrived). fault: "lost" says yes and keeps nothing, "down" answers with an error"""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    got = []; page = doc.replace("</body>", DRIVE + "</body>", 1).encode()
    class Host(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def answer(self, code, body, kind): self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self): self.answer(200, page, "text/html; charset=utf-8") if self.path.split("?")[0] == "/" else self.answer(404, b"", "text/plain")
        def do_POST(self):
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 60000))); F = {k: str(v) for k, v in d["fields"].items()}; got.append(d["form"])
                if fault == "down": return self.answer(500, b"{}", "application/json")
                if fault != "lost": studio.inquiry(s["id"], d["form"], F.pop("name", ""), **{k: F.pop(k, "") for k in ("email", "phone", "message")}, **{k: v for k, v in F.items() if k.isidentifier() and k not in ("site", "form")})
                self.answer(200, b'{"ok":true}', "application/json")
            except Refused as e: self.answer(422, json.dumps({"say": str(e)}).encode(), "application/json")
    v = ThreadingHTTPServer(("127.0.0.1", 0), Host); v.daemon_threads = True; threading.Thread(target=v.serve_forever, daemon=True).start(); return v, f"http://127.0.0.1:{v.server_address[1]}/", got


def walk(s, want, rev=None, fault="", connected=True):
    """-> {"steps": [{"k", "ok", "t", "pic"}], "ok", "folder"}"""
    from urllib.parse import quote, unquote
    doc = studio.html(s["id"], rev, "final"); doc = re.sub(r'data-to="[^"]*"', 'data-to="/form"' if connected else 'data-to=""', doc); id = secrets.token_hex(4); note = f"Test visit {id}"; v, url, got = staging(doc, s, fault); f = store.home() / "sites" / "visits" / id; f.mkdir(parents=True, exist_ok=True); began = time.time()
    try:
        dom = run_page(url + f"?want={quote(want)}&note={quote(note)}"); m = re.search(r'data-walk="([^"]*)"', dom or "")
        if not m: raise Refused("The browser opened the page but could not walk through it.", "failed")
        L = [x for x in json.loads(unquote(H.unescape(m[1]))) if x["k"] != "note"]
        for n, x in enumerate(L, 1):
            pic = f / f"{n}-{x['k']}.png"; x["pic"] = str(pic) if run_page(url + f"?stop={STEPS.index(x['k']) + 1}&want={quote(want)}&note={quote(note)}", shot=pic) else ""
    finally: v.shutdown(); v.server_close()
    if L[-1]["k"] == "send":
        i = next((i for i in store.find("inquiry", client=s["client"], site=s["id"], limit=500) if i["key"] in got and i["made"] >= began - 1), None); t = store.get(i["task"]) if i and i["task"] else None
        L += [{"k": "inbox", "ok": bool(i), "t": f"{i['name']}, request {i['id'][-6:]}" if i else "nothing arrived", "id": i["id"] if i else "", "pic": ""}, {"k": "task", "ok": bool(t and t["status"] == "open"), "t": t["title"] if t else "no task was made", "id": t["id"] if t else "", "pic": ""}]
    return {"steps": L, "ok": len(L) == 6 and all(x["ok"] for x in L), "folder": str(f), "rev": rev or studio.page_of(s)["rev"], "want": want}


def replay(r, title):
    """the visit as one page with its pictures, for looking at it again"""
    import base64
    pic = lambda x: f'<img alt="{H.escape(NAMES[x["k"]])}" src="data:image/png;base64,{base64.b64encode(pathlib.Path(x["pic"]).read_bytes()).decode()}">' if x["pic"] else ""
    f = pathlib.Path(r["folder"]) / "replay.html"; f.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{H.escape(title)}</title><style>body{{background:#000;color:#eee;font:16px/1.5 system-ui;margin:0;padding:24px}}ol{{display:flex;gap:20px;overflow-x:auto;padding:0;list-style:none}}li{{flex:0 0 260px}}img{{width:100%;border-radius:12px;border:1px solid #333}}.no b{{color:#ff8f8f}}</style><h1>{H.escape(title)}</h1><ol>"""
        + "".join(f'<li class="{"yes" if x["ok"] else "no"}"><b>{i}. {NAMES[x["k"]]}: {"yes" if x["ok"] else "no"}</b><p>{H.escape(x["t"])}</p>{pic(x)}</li>' for i, x in enumerate(r["steps"], 1)) + "</ol></html>", "utf-8"); return str(f)


@tool("site_visit", "Send a made-up customer through a finished site: find a service, send the form, read the answer, then check the inbox and the follow-up task; every step with a picture", AG, "write", {"site": T, "want": T, "fault": {**T, "enum": ["", "lost", "down", "unconnected"]}}, ready=lambda: True if chrome() or pathlib.Path("/opt/pw-browsers/chromium").exists() else "I need Chrome or Edge on this computer for that.",
      hear=[r"^(?:walk|go) through (?P<site>.+?) (?:as|like) a customer(?: (?:who (?:wants|needs|is looking for)|looking for) (?P<want>.+))?$", r"^(?:send|run) a (?:test|made-up|pretend|fake) customer (?:through|to|on) (?P<site>.+?)(?: (?:who (?:wants|needs|is looking for)|looking for) (?P<want>.+))?$"])
def site_visit(ctx, site="", want="", fault=""):
    s = site_(re.sub(r"^(?:the |this |our )?(?:site|website)$|(?:the |our )?(?:site|website) (?:of|for) ", "", site)); p = studio.page_of(s); want = re.sub(r"^(?:a|an|the|some|our|your) ", "", want.strip(" .!?"), flags=re.I) or next((i.get("name") or i.get("head") or "" for x in p["sections"] if x["type"] in ("services", "house") for i in x.get("items") or []), "")
    r = walk(s, want, None, "" if fault == "unconnected" else fault, fault != "unconnected"); no = next((x for x in r["steps"] if not x["ok"]), None); lie = bool(no and no["k"] == "inbox" and next(x for x in r["steps"] if x["k"] == "send")["ok"]); was = next(iter(store.find("visit", client=s["client"], site=s["id"], limit=1)), None); v = store.put("visit", {"title": f"Test customer on {s['title']}, version {r['rev']}", "site": s["id"], **r, "of_rev": r.pop("rev"), "day": time.strftime("%Y-%m-%d")}, client=s["client"], by=ctx["agent"]); f = replay(r, v["title"])
    for x in r["steps"]: x["shot"] = store.put("file", {"title": f"{NAMES[x['k']]} ({v['title']})", "path": x["pic"], "text": ""}, key=x["pic"], scope="test", client=s["client"], by=ctx["agent"])["id"] if x["pic"] else ""
    v = store.put("visit", {"replay": f, **({"proves": was["id"]} if was and not was["ok"] and r["ok"] else {})}, id=v["id"], by=ctx["agent"]); store.link(v["id"], s["id"], "about")
    if no: store.put("task", {"title": f"Repair {s['title']}: {NAMES[no['k']][0].lower() + NAMES[no['k']][1:]}", "status": "open", "why": no["t"], "next": "Look at the replay", "due": ""}, key=f"visit:{s['id']}:{no['k']}", client=s["client"], by=ctx["agent"])
    fixed = [t for t in store.find("task", client=s["client"], limit=500, status="open") if str(t["key"]).startswith(f"visit:{s['id']}:")] if r["ok"] else []; [store.put("task", {"status": "done", "closed_at": time.strftime("%Y-%m-%dT%H:%M"), "why": f"Proven by the visit {v['id'][-6:]}"}, id=t["id"], by=ctx["agent"], keep=False) for t in fixed]
    line = "; ".join(f"{NAMES[x['k']][0].lower() + NAMES[x['k']][1:]}: {'yes' if x['ok'] else 'no'}" for x in r["steps"])
    say = f"A made-up customer came for \"{want}\" and got through all of it, down to the request in the inbox and the follow-up task." if r["ok"] else f"A made-up customer came for \"{want}\" and got stuck: {no['t'].rstrip('.')}." + (" The page thanks them, but nothing arrived: that would lose real customers." if lie else "") + " A repair task is on your list."
    return out(s, say + (f" That proves the repair: the visit before failed at \"{NAMES[next(x for x in was['steps'] if not x['ok'])['k']]}\"." if v.get("proves") else ""), detail=f"{line}. {n_(sum(bool(x['pic']) for x in r['steps']), 'picture')} and the replay are in {f}. It ran only on this computer, into the test inbox.", visit=v["id"], want=want, steps=r["steps"], passed=r["ok"], replay=f, false_thanks=lie, proves=v.get("proves", ""))
