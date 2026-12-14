"""Payout thermometer v2 (12-13 night, owner: "we should make the thermometer really high quality").

    python -X utf8 -m tests.test_thermo          (about 40 s; no network: every request off the local port is aborted)

renaissance/mffu.html?a=atlas at 390x844 with the fake PC post of tests.test_ascend_bots, ATLAS's sim profit set to -$60, $635,
$1,330, $1,420 and $2,350:
- the tags (the most one request can be, the first payout, $0, You) never overlap and stay inside the card;
- the big number ends on the right $ (to the first payout, or the ask once ready) and the line under the bar says the right step
  (to go / past the first line: ask $250 / past both lines: ask the most);
- the liquid's surface sits on the $ scale (the meniscus y matches the profit) and the bulb is drawn over the column's foot;
- 0 page errors, no sideways scroll; with reduced motion: no animation class, no bubbles, the number drawn at once.
"""
from __future__ import annotations

import copy
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests import test_ascend_bots as T  # noqa: E402

check = AK.check
JS = """() => {
  const c = document.querySelector('.thermo-card'); if (!c) return null;
  const cr = c.getBoundingClientRect();
  const tags = [...c.querySelectorAll('.th-tag')].map((t) => { const r = t.getBoundingClientRect(); return { cls: t.className, top: r.top, bottom: r.bottom, left: r.left, right: r.right }; });
  const men = c.querySelector('.th-svg .men');
  const liq = c.querySelector('.th-svg g[clip-path]');
  return { big: c.querySelector('.th-big').textContent, path: (c.querySelector('.th-pathl') || {}).textContent || '', tags, card: { left: cr.left, right: cr.right },
           men: men ? +men.getAttribute('cy') : null, bulbLast: liq ? liq.lastElementChild.tagName : '', anim: c.classList.contains('th-anim'),
           bubbles: c.querySelectorAll('.bub').length, you: (c.querySelector('.th-tag.you b') || {}).textContent || '' };
}"""


def with_profit(lite, v):
    L = copy.deepcopy(lite)
    for r in L["nt"]["a"]:
        if r[1] == "atlas":
            r[4] = v
    return L


def main():
    now = int(time.time()) - 60
    lite, trades, review, news, money, replay = T.fixtures(now)
    srv, origin = AK.serve(overrides={"/money/truth.json": json.dumps(money), "/trading/trades.json": json.dumps(trades), "/nq/week_review.json": json.dumps(review),
                                      "/nq/news_week.json": json.dumps(news), "/nq/replay/index.json": json.dumps(replay)})
    # profit -> (big number, words the line under the bar must hold)
    cases = {-60: ("$1,410", "$1,410 to go"), 635: ("$715", "$715 to go"), 1330: ("$20", "$20 to go"),
             1420: ("$250", "Past the first line: ask MFFU for $250 now"), 2350: ("$1,000", "Past both lines: ask MFFU for the most, $1,000")}
    try:
        with AK.browser() as br:
            for v, (big, words) in cases.items():
                ctx, p, errs, seen, off = AK.page(br, origin, mock={T.TOPIC: T.ndjson(with_profit(lite, v))})
                p.goto(f"{origin}/renaissance/mffu.html?a=atlas", wait_until="load")
                p.wait_for_function("window.HQ && window.HQ.ready()", timeout=30000, polling=200)
                p.wait_for_timeout(1500)                         # the count-up runs 1.1 s
                r = p.evaluate(JS)
                if not r:
                    check(f"${v}: the thermometer card is drawn", False, "no .thermo-card")
                    ctx.close()
                    continue
                t = sorted(r["tags"], key=lambda x: x["top"])
                clash = [(a["cls"], b["cls"]) for a, b in zip(t, t[1:]) if b["top"] < a["bottom"] - 0.5]
                inside = all(x["left"] >= r["card"]["left"] - 0.5 and x["right"] <= r["card"]["right"] + 0.5 for x in t)
                check(f"${v}: 4 tags, none overlap, all inside the card", len(t) == 4 and not clash and inside, (len(t), clash, inside))
                check(f"${v}: the big number ends on {big}; the line under the bar says '{words}'", r["big"] == big and words in r["path"], (r["big"], r["path"]))
                want = 268 - max(0, min(1, max(0, v) / 2100)) * 240
                check(f"${v}: the liquid's surface sits on the $ scale (y {want:.0f}); the bulb is drawn over the column's foot",
                      r["men"] is not None and abs(r["men"] - want) < 0.6 and r["bulbLast"] == "circle", (r["men"], r["bulbLast"]))
                check(f"${v}: 0 page errors, no sideways scroll, the You tag names the profit", not errs and AK.no_sideways(p) and r["you"].startswith("You"), (errs[:2], r["you"]))
                ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True, mock={T.TOPIC: T.ndjson(with_profit(lite, 635))})
            p.goto(f"{origin}/renaissance/mffu.html?a=atlas", wait_until="load")
            p.wait_for_function("window.HQ && window.HQ.ready()", timeout=30000, polling=200)
            r = p.evaluate(JS)
            check("reduced motion: no rise/count-up class, no bubbles, the number drawn at once ($715)", r and not r["anim"] and r["bubbles"] == 0 and r["big"] == "$715", r)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
    AK.finish()
