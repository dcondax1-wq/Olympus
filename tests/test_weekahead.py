"""WEEK AHEAD card (tools/weekahead.py -> nq/weekahead.json, nq/weekahead.js). Offline.  python -X utf8 -m tests.test_weekahead"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import weekahead as W

def main():
    j = W.build("2026-11-30")
    assert [d["wd"] for d in j["days"]] == ["Mon", "Tue", "Wed", "Thu", "Fri"]
    ev = {d["day"]: d["events"] for d in j["days"]}
    assert any("Non-Farm" in e["what"] for e in ev["2026-12-04"]), "NFP Fri"
    assert any(e["t"] == "15:33" for e in ev["2026-12-01"]), "keep-alive Tue 15:33"
    assert any("LAST DAY" in e["what"] for e in ev["2026-12-02"]), "7-day last day Wed"
    assert any(r["day"] == "2026-12-10" for r in j["reminders"]), "roll Dec 10"
    from engine import hidden_bots          # f2-nqpage: a hidden bot (dashboard_view.json, BLITZ since 2026-11-15) is never in the published file
    hid = hidden_bots.hidden()
    assert [b["id"] for b in j["bots"]] == [x for x in ["lit", "atlas", "poseidon", "blitz"] if x not in hid] and j["hidden_bots"] == list(hid)
    assert "blitz" not in hid or "BLITZ" not in json.dumps(j, ensure_ascii=False), "BLITZ off the file while hidden"
    assert j["bots"][0]["cap"] == 80.0 and j["paper_only"]
    assert not re.search(r"\d{6,}", json.dumps({k: v for k, v in j.items() if k != "bars_to"})), "no account ids"
    css = open(os.path.join(ROOT, "tools/web_public/nq/weekahead.css")).read()
    assert not re.search(r"font-size:\s*(?:[0-9]|1[01])(?:\.\d+)?px", css), "text >= 12px"
    if subprocess.run(["which", "node"], capture_output=True).returncode == 0:
        r = subprocess.run(["node", "-e", "const {weekModel}=require('./tools/web_public/nq/weekahead.js');const J=require('./tools/web_public/nq/weekahead.json');const m=weekModel(J,'2026-12-04');if(m.days.length!==5||!m.days[4].today||!m.days[4].hot||weekModel(null).has)process.exit(1);const o=weekModel({start:'a',end:'b',days:[],bots:[{id:'lit'},{id:'blitz'}]},'2026-12-04');if(o.bots.length!==1||o.bots[0].id!=='lit')process.exit(2)"], cwd=ROOT)
        assert r.returncode == 0, "js model"
    print("test_weekahead OK")

if __name__ == "__main__":
    main()
