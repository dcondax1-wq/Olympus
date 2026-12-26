"""Hubs of Olympus, JARVIS and Knowledge (lane d-ops): files exist and parse, nothing private, sources on numbers, the small logic is right.
Run: python tests/test_d_ops.py   (no network, a few seconds)"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUBS = os.path.join(ROOT, "tools", "web_public", "renaissance", "intel", "hubs")
DATA = os.path.join(ROOT, "tools", "web_public", "renaissance", "intel", "data")
IDS = ("olympus-overview olympus-activity olympus-evolution system-health data-health integrations automation costs jarvis-command jarvis-activity "
       "jarvis-memory jarvis-performance jarvis-learning jarvis-opportunities ai-operations knowledge-vault research-hq knowledge-graph discoveries unknown lessons").split()
bad = []
def ok(c, say):
    print(("  ok   " if c else "  FAIL ") + say)
    if not c: bad.append(say)
def rd(p): return open(p, encoding="utf-8").read()

files = [i + ".js" for i in IDS] + ["ops-kit.js", "ops.css"]
ok(all(os.path.exists(os.path.join(HUBS, f)) for f in files), "21 hubs, the kit and the css exist")
js = {f: rd(os.path.join(HUBS, f)) for f in files}
for i in IDS: ok(f"hub('{i}'," in js[i + ".js"], f"{i} says its registry id")
for i in IDS: ok(re.search(r"\bsrc\(", js[i + ".js"]) is not None, f"{i} names a source")
allt = "\n".join(js.values())
ok(not re.search(r"innerHTML|insertAdjacentHTML|document\.write|\beval\(", allt), "text only, never markup")
ok(not re.search(r"claude-(opus|sonnet|haiku|fable)|\bgpt-\d", allt, re.I), "no model name")
ok(not re.search(r"font(-size)?:[^;}]*\b([0-9]|1[0-2])px[ /;}]", js["ops.css"]), "no text under 13 px")
data = {f: rd(os.path.join(DATA, f)) for f in sorted(os.listdir(DATA)) if f.startswith("ops-")}
ok(len(data) >= 12, "the 12 data files exist")
hid = "bl" + "itz"
for f, t in data.items():
    d = json.loads(t); ok(bool(d.get("at") and d.get("src")), f"{f} has its time and source")
    ok(hid not in t.lower() and "@gmail" not in t and not re.search(r"gsk_|sk-ant|ghp_|github_pat_", t), f"{f} holds nothing private")
ok(hid not in allt.lower(), "the hidden bot is not named in the hubs")
r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "intel_ops_build.py"), "--check"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
ok(r.returncode == 0, "the builder's own check is green " + r.stdout[-200:])
NODE = r"""
const u=(f)=>import('file://'+process.argv[1]+'/'+f);const T=(c,s)=>console.log((c?'  ok   ':'  FAIL ')+s);
const {near}=await u('lessons.js'),{chain}=await u('knowledge-graph.js'),{merge}=await u('jarvis-learning.js'),{due}=await u('automation.js'),K=await u('ops-kit.js');
const I=[{t:'Trail the stop after 2R',x:'lost money',d:'2026-01-01'},{t:'Skip Mondays',x:'no edge',d:'2026-01-01'},{t:'Bigger size on Mondays',x:'fails more',d:'2026-01-01'}];
T(near(I,'bigger size on Mondays')[0].x===I[2],'the closest failed idea comes first');T(near(I,'moon phase astrology').length===0,'an unknown idea finds nothing');
const g={adj:[[1,3],[0,2],[1,3],[0,2]],grp:(i)=>[i===3?'day':'rule']};T(chain(g,0,2).join()==='0,1,2','a chain avoids calendar notes');
const m=merge({at:'2026-01-01',journal:[{p:'A',t:'x better vs its own average',d:'2026-01-02',s:'watching'},{p:'A',t:'x better vs its own average - FADED: no',d:'2026-01-02',s:'rejected'},{p:'A',t:'y',d:'2026-01-02',s:'watching'}]});
T(m.journal.length===2&&m.journal[0].s==='flips'&&m.journal[1].s==='watching','a lesson dropped and taken back is called that');
const d=due({when:[['3h','']],runs:[new Date(Date.now()-4*36e5).toISOString()]});T(d.next===null&&!d.late,'an overdue 3-hour job has no time in the past as its next run');
T(K.plain('a-lane: One thing (tools/x.py); two things')==='One thing','plain titles');T(K.T('2026-12-08T09:30 ET')===Date.parse('2026-12-08T14:30Z'),'ET times');
T(K.find([{a:'stop size'},{a:'size'}],'stops',(x)=>[x.a,'']).length===1,'search joins word endings');
"""
r = subprocess.run(["node", "--input-type=module", "-e", NODE, HUBS], capture_output=True, text=True, stdin=subprocess.DEVNULL)
print(r.stdout, end="")
if r.returncode or "FAIL" in r.stdout or "ok" not in r.stdout: bad.append("logic " + r.stderr[-400:])
print(f"{'RED' if bad else 'GREEN'} d-ops: {len(bad)} failed"); [print("  -", b) for b in bad]
sys.exit(1 if bad else 0)
