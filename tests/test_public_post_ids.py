"""NO ACCOUNT ID ON THE PUBLIC POST (lead 2026-12-03, QA: the PC's public status post carried "ATLAS MFFUSFBLDR…dddd" (real last-4) in glance
bots[].mode and ck.pl, "routing to MFFUEVBLDR…dddd through NinjaTrader" in pc_verdict.reason and at.a[].l4 "dddd").
tools/pc_report.public -> tools/site_privacy.public_status -> no_last4: a masked id becomes the account's public label (from the post's
own {l4, nm} rows), every l4 / last4 field goes (readers match by "id"). Fed real-shaped ids, the public JSON holds no MFFU id prefix,
no …dddd / ··dddd, no digit run of 4+ from the id and no l4 key.     python -X utf8 -m tests.test_public_post_ids
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FAILS = []
IDS = {"50": "MFFUEVBLDR000009871", "a25": "MFFUSFBLDR000009872", "r25": "MFFUEVRPD000009873"}   # real-shaped, made up


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{str(detail)[:400]}]"))
    if not ok:
        FAILS.append(name)


def post() -> dict:
    return {
        "v": 1, "kind": "le-live", "lite": True, "t": 1795700000,
        "mf": {"a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K", "l4": "9871"}, {"id": "atlas", "nm": "ATLAS funded 25K", "l4": "9872"},
                     {"id": "rapid", "nm": "Rapid 25K", "l4": "9873"}]},
        "glance": {"bots": [{"id": "atlas", "mode": f"ATLAS {IDS['a25']}"}, {"id": "lit", "mode": f"LIT {IDS['50']} armed"}]},
        "ck": {"pl": [["ATLAS", "run", f"running, armed (ATLAS {IDS['a25']})"], ["LIT", "run", f"running on {IDS['r25']}"]]},
        "pc_verdict": {"reason": f"routing to {IDS['50']} through NinjaTrader"},
        "at": {"a": [{"id": "atlas", "l4": "9872", "tr": [[1, 2, "L", 1, 21000.25, 20990.0, 21020.0, "tg", 50, 1.0]]}]},
    }


def leaks(o) -> list:
    raw = json.dumps(o, ensure_ascii=False)
    out = []
    if re.search(r"MFFU[A-Z]+", raw):
        out.append("MFFU prefix")
    if re.search(r"(?:…|\.\.\.|··)\s?\d{4}", raw):
        out.append("…dddd")
    for v in IDS.values():
        if v[-4:] in raw:
            out.append("last4 " + v[-4:])
    if re.search(r'"(?:l4|last4|a4)"\s*:', raw):
        out.append("l4 key")
    return out


READERS_JS = r"""
import fs from 'fs'; import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const W = process.cwd() + '/tools/web_public/';
const post = JSON.parse(fs.readFileSync('tests/fixtures/nq_home/real_post_2026-11-27.json', 'utf8'));
const strip = (o) => JSON.parse(JSON.stringify(o, (k, v) => (['l4', 'last4', 'a4'].includes(k) ? undefined : v)));
try { require(W + 'pc_feed.js'); } catch (e) {}
const PF = await import(W + 'pillars/pillarsfeed.js');
const M = require(W + 'business/mffumodel.js');
const plan = JSON.parse(fs.readFileSync(W + 'business/accounts.json', 'utf8'));
const now = (post.t || 1795700000) + 60;
const run = (lite) => ({ acct: PF.cardsFrom({ lite, home: {}, nowS: now, feed: globalThis.PC_FEED }).cards, biz: M.cards({ lite, plan }, now) });
const a = run(post), b = run(strip(post));
const ja = JSON.stringify(a), jb = JSON.stringify(b);
console.log(JSON.stringify({ same: ja === jb, nA: a.acct.length, nB: a.biz.length, digits: /(^|[^0-9.])(1111|2222|3333|4444)([^0-9]|$)/.test(ja), }));
"""


def main() -> int:
    from tools import site_privacy as SP
    from tools import pc_report as PR
    p = post()
    pub = SP.public_status(copy.deepcopy(p), extra=())
    check("a. site_privacy.public_status: no MFFU prefix, no …dddd, no last-4 digits, no l4 key", not leaks(pub), leaks(pub))
    check("a. ids become the public labels", pub["pc_verdict"]["reason"] == "routing to Zlarior 50K through NinjaTrader"
          and pub["glance"]["bots"][0]["mode"] == "ATLAS funded 25K" and "(ATLAS funded 25K)" in pub["ck"]["pl"][0][2]
          and pub["ck"]["pl"][1][2] == "running on Rapid 25K", json.dumps(pub)[:400])
    check("a. readers keep the account id to match on (mf.a[].id, at.a[].id)", [a["id"] for a in pub["mf"]["a"]] == ["mffu50k_eval", "atlas", "rapid"]
          and pub["at"]["a"][0]["id"] == "atlas" and pub["at"]["a"][0]["tr"])
    unk = SP.public_status({"pc_verdict": {"reason": "routing to MFFUEVBLDR000004444"}}, extra=())
    check("a. an id with no label in the post: 'an MFFU account', never digits", unk["pc_verdict"]["reason"] == "routing to an MFFU account", unk)
    odd = SP.public_status({"g": ["route mffuevbldr000009871", "funded MFFUSFBLD25K000009872", "APEX-000009873", "the plan…2026 LIT", "cut the…2026 x"]}, extra=())["g"]
    check("a. lower case / letters+digits / hyphen ids go too; a cut sentence before a year ('…2026') is left alone",
          odd[:3] == ["route an MFFU account", "funded an MFFU account", "an MFFU account"] and odd[3:] == ["the plan…2026 LIT", "cut the…2026 x"], odd)
    pub2 = PR.public(copy.deepcopy(p))
    check("b. pc_report.public (every public post: core, parts, chart, board) is clean", isinstance(pub2, dict) and not leaks(pub2), leaks(pub2))
    labels = SP._labels({"c": p})
    part = PR.public({"x": {"ck": {"pl": [["ATLAS", "run", f"armed ({IDS['a25']})"]]}}}, labels)
    check("b. a part without the mf rows still gets the label (labels from the whole post)", part["x"]["ck"]["pl"][0][2] == "armed (ATLAS funded 25K)", part)
    tj = open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8").read()
    src = open(os.path.join(ROOT, "tools", "trading_export.py"), encoding="utf-8").read()
    check("c. trading/trades.json (public, rebuilt nightly by tools/trading_export.py) carries no a4 / l4, and the exporter writes none",
          '"a4"' not in tj and '"l4"' not in tj and '"a4":' not in src and "\"a4\": t.get" not in src)
    fx = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")
    doc = json.load(open(fx, encoding="utf-8"))
    raw = json.dumps(doc)
    check("c. the real post fixture holds fake ids only (…1111 / …2222, l4 1111-4444)", not re.search(r"60(1[6-9]|20)\b", raw), re.findall(r".{20}60(?:1[6-9]|20)", raw)[:3])
    clean = SP.public_status(doc, extra=())
    check("c. the real post fixture through the public pass: no …dddd, no l4", not re.search(r"(?:…|\.\.\.)\d{4}", json.dumps(clean, ensure_ascii=False))
          and '"l4"' not in json.dumps(clean))
    import shutil
    import subprocess
    if shutil.which("node"):
        r = subprocess.run(["node", "--input-type=module", "-e", READERS_JS], cwd=ROOT, capture_output=True, text=True, timeout=120)
        try:
            o = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            o = {"err": (r.stdout + r.stderr)[-300:]}
        check("d. readers: an OLD post (with l4) and a NEW post (without) give the same Accounts cards and business cards (matched by id)",
              o.get("same") is True and o.get("nA", 0) >= 3 and o.get("nB", 0) >= 3, o)
        check("d. readers: no last-4 digits in those cards", o.get("digits") is False, o)
    print(f"\ntest_public_post_ids: {'OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
