"""FRESHNESS SLA + EXPIRY CHIPS (day-ascA 2026-12-07, ASC-088 / ASC-098).

  a. tools/freshness.py  parse_time, file_time, a fixture site: fresh / stale / nodate / missing / sample, --check exit codes, the table covers the CRONOS files
  b. olympus/sla.json    written by freshness.py --write, every row has status + max_h, no invented date (nodate rows have asof null)
  c. olympus/asof.js     (node) verdict: stale / fresh / sample / unknown = no change; weekend hours do not age a nightly file
  d. wiring              gate home, NQ home and the Fleet Plan carry data-asof-src keys that exist in the SLA table, and load asof.js
    python -X utf8 -m tests.test_freshness
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import freshness as F  # noqa: E402

check = AK.check
PUB = os.path.join(ROOT, "tools", "web_public")
NOW = 1796662800.0   # Mon 2026-12-07 12:20 ET


def put(root, rel, obj):
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def main():
    # a
    check("a. parse_time: epoch, ISO, 'ET' text, date alone, junk", F.parse_time(1796000000) == 1796000000.0 and F.parse_time("2026-12-04T08:19:19Z") == 1796372359.0
          and F.parse_time("2026-12-02 08:48 ET") == F.parse_time("2026-12-02T13:48:00Z") and F.parse_time("2026-12-03") and F.parse_time("soon") is None and F.parse_time(True) is None)
    check("a. file_time: first honest key, none when the file says nothing", F.file_time({"built": "2026-12-04"}) and F.file_time({"x": 1}) is None and F.file_time([]) is None)
    tmp = tempfile.mkdtemp()
    try:
        t = F.table()
        fresh_t, old_t = "2026-12-07T15:00:00Z", "2026-11-01T15:00:00Z"
        for rel in t:
            put(tmp, rel, {"asof": fresh_t})
        put(tmp, "fates/fates.json", {"built": old_t})
        put(tmp, "brain/learn.json", {"nothing": 1})
        put(tmp, "nq/strategies.json", {"asof": fresh_t, "sample": True})
        os.remove(os.path.join(tmp, "tree", "tree.json"))
        rep = F.evaluate(tmp, NOW)
        st = {k: v["status"] for k, v in rep["files"].items()}
        check("a. fixture statuses: stale / nodate / sample / missing / fresh", st["fates/fates.json"] == "stale" and st["brain/learn.json"] == "nodate" and st["nq/strategies.json"] == "sample"
              and st["tree/tree.json"] == "missing" and st["nq/brief.json"] == "fresh", st)
        check("a. breaches counted (4), a nodate row has asof null", rep["breaches"] == 4 and rep["files"]["brain/learn.json"]["asof"] is None, rep["breaches"])
        check("a. the table has the CRONOS files and the strategies page", {"fates/fates.json", "pantheon/pantheon.json", "tree/tree.json", "prometheus/forge.json", "nq/strategies.json"} <= set(t))
        r1 = F.main(["--check", "--root", tmp, "--now", str(NOW)])
        for rel in ("fates/fates.json", "brain/learn.json", "nq/strategies.json"):
            put(tmp, rel, {"asof": fresh_t})
        put(tmp, "tree/tree.json", {"asof": fresh_t})
        r0 = F.main(["--check", "--root", tmp, "--now", str(NOW)])
        check("a. --check exits 1 with breaches and 0 when all are fresh", r1 == 1 and r0 == 0, (r1, r0))
        wk = F.evaluate(tmp, NOW + 2 * 86400)   # Wed 12:20 ET: a nightly file made Mon 11:00 ET is ~49 weekday h old -> stale; a Fri-night file on Sunday would not be
        check("a. a file 2 days old is stale for a nightly SLA", wk["files"]["nq/brief.json"]["status"] == "stale")
        sat = F.evaluate(tmp, F.parse_time("2026-12-06T22:00:00Z"))
        put(tmp, "nq/brief.json", {"asof": "2026-12-04T22:00:00Z"})
        sat = F.evaluate(tmp, F.parse_time("2026-12-07T05:00:00Z"))
        check("a. weekend hours do not age a nightly file (Fri night -> Mon 00:00 ET is fresh)", sat["files"]["nq/brief.json"]["status"] == "fresh", sat["files"]["nq/brief.json"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # b
    sla = json.load(open(os.path.join(PUB, "olympus", "sla.json"), encoding="utf-8"))
    rows = sla.get("files", {})
    check("b. sla.json: v 1, files, breaches count matches", sla.get("v") == 1 and rows and sla.get("breaches") == sum(1 for r in rows.values() if r["status"] != "fresh"))
    check("b. every row has status + max_h; nodate / missing rows carry no date", all(r.get("status") in ("fresh", "stale", "nodate", "missing", "sample") and r.get("max_h") for r in rows.values())
          and all(r["asof"] is None for r in rows.values() if r["status"] in ("nodate", "missing", "sample")))
    check("b. the committed sla.json is not the sample file's date (nq/strategies.json = sample)", rows.get("nq/strategies.json", {}).get("status") in ("sample", "fresh"))

    # c
    if not shutil.which("node"):
        check("c. node is installed", False, "node not found")
    else:
        js = r"""
const A=require(process.argv[1]); const D=(s)=>Date.parse(s); const out={};
const row=(asof,max,wd)=>({asof,max_h:max,weekday:wd,status:'x'});
out.stale=A.verdict(row('2026-11-20T10:00:00Z',36,true),D('2026-12-07T20:00:00Z')).state;
out.fresh=A.verdict(row('2026-12-07T10:00:00Z',36,true),D('2026-12-07T20:00:00Z')).state;
out.sample=A.verdict({status:'sample'},D('2026-12-07T20:00:00Z')).state;
out.none1=A.verdict({status:'nodate',asof:null,max_h:36},D('2026-12-07T20:00:00Z')).state;
out.none2=A.verdict(null,1).state; out.none3=A.verdict(row('junk',36,true),1).state;
out.weekend=A.verdict(row('2026-12-04T22:00:00Z',36,true),D('2026-12-07T07:00:00Z')).state;   // Fri 5pm ET -> Mon 2am ET: 9 weekday h
out.cal=A.verdict(row('2026-12-04T22:00:00Z',36,false),D('2026-12-07T07:00:00Z')).state;      // calendar hours: 57 h
out.label=A.label(D('2026-11-20T15:00:00Z'));
// scan on a tiny fake document
const mk=()=>{const cls=new Set();return {classList:{add:x=>cls.add(x),remove:x=>cls.delete(x),contains:x=>cls.has(x)},attrs:{},getAttribute(k){return this.attrs[k]||null},nextElementSibling:null,parentNode:null,hidden:false,id:'c'}};
const el=mk(); el.attrs['data-asof-src']='a.json'; const kids=[el]; el.parentNode={insertBefore(n,ref){el.nextElementSibling=n;n.classList=n.classList||{contains:()=>true};kids.push(n);},removeChild(){}};
global.document={getElementById:()=>null,createElement:()=>({className:'',setAttribute(){},classList:{contains:c=>c==='asof-chip'},getAttribute:()=>'c',set textContent(v){this._t=v},get textContent(){return this._t}}),head:{appendChild(){}},querySelectorAll:()=>[el]};
A.setSla({files:{'a.json':row('2026-11-20T10:00:00Z',36,true)}}); A.scan(document,D('2026-12-07T20:00:00Z'));
out.scanGrey=el.classList.contains('asof-stale'); out.chip=el.nextElementSibling&&el.nextElementSibling.textContent;
const el2=mk(); el2.attrs['data-asof-src']='gone.json'; global.document.querySelectorAll=()=>[el2]; A.scan(document,D('2026-12-07T20:00:00Z')); out.missingNoChange=!el2.classList.contains('asof-stale');
console.log(JSON.stringify(out));
"""
        p = subprocess.run(["node", "-e", js, os.path.join(PUB, "olympus", "asof.js")], capture_output=True, text=True, timeout=60)
        try:
            o = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception:
            o = {}
        check("c. asof.js ran in node", bool(o), p.stderr[-400:])
        check("c. verdicts: stale, fresh, sample, unknown = none", o.get("stale") == "stale" and o.get("fresh") == "fresh" and o.get("sample") == "sample"
              and o.get("none1") == o.get("none2") == o.get("none3") == "none", o)
        check("c. a weekend does not age a weekday SLA; calendar hours do", o.get("weekend") == "fresh" and o.get("cal") == "stale", o)
        check("c. scan: a stale file greys the card with 'as of Nov 20'; a file not in sla.json changes nothing", o.get("scanGrey") is True and o.get("chip") == "as of Nov 20" and o.get("missingNoChange") is True, o)

    # d
    for page, keys in (("gate/index.html", ["business/decisions.json", "kalshi/k8.json"]), ("nq/index.html", ["nq/brief.json"]), ("business/plan.html", ["business/decisions.json", "business/fleet_plan.json"])):
        h = open(os.path.join(PUB, *page.split("/")), encoding="utf-8").read()
        found = re.findall(r'data-asof-src="([^"]+)"', h)
        ks = [k for f in found for k in f.split()]
        check(f"d. {page}: asof.js loaded once, data-asof-src keys {keys} are all in the SLA table", h.count("olympus/asof.js") == 1 and set(keys) <= set(ks) and all(k in rows for k in ks), (found,))
    check("d. asof.js is GET-only, no storage, no blitz", not re.search(r"localStorage|sessionStorage|method:\s*'POST'|blitz", open(os.path.join(PUB, "olympus", "asof.js"), encoding="utf-8").read(), re.I))
    AK.finish()


if __name__ == "__main__":
    main()
