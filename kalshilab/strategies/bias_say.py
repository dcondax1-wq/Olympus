"""'Will X say Y': the word's own record against the price. Watched only (level 0, no range), so the engine never sizes it: it only collects forward evidence.

The record = in how many earlier events of the same series the same word was said (research/kalshi26/k-bias/words.json, refreshed by words.py)."""
from __future__ import annotations

import json
import os

from ..base import Strategy

SNAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "research", "kalshi26", "k-bias", "words.json")
GAP, MAX_SPREAD, PULL, TOP = .10, .06, 4, 20


def norm(w):
    return " ".join(sorted(x.strip().lower() for x in w.replace("(", "/").replace(")", "").split("/") if x.strip()))


class SaidBefore(Strategy):
    id = "bias_say"
    name = "Said it before"
    level = 0
    info = {"hypothesis": "A word a speaker used in most earlier events is priced too low, a word he rarely used too high.",
            "fails": "The price already knows the record, or the subject of the next speech is different."}

    def __init__(self, words=None):
        self._words = words

    def words(self):
        if self._words is None:
            try:
                with open(SNAP, encoding="utf-8") as f:
                    self._words = json.load(f)["words"]
            except (OSError, ValueError, KeyError):
                self._words = {}
        return self._words

    def scan(self, ctx):
        out = []
        for e in ctx.events:
            rec = self.words().get(e.get("series_ticker") or "")
            for m in (e.get("markets") or []) if rec else []:
                word = (m.get("custom_strike") or {}).get("Word") or m.get("yes_sub_title") or ""
                said, n = rec.get(norm(word), (0, 0))
                b, _, a, _ = ctx.quote(m)
                if n < 4 or b is None or a is None or a - b > MAX_SPREAD + 1e-9 or not ctx.tradable(m):
                    continue
                fair = (said + PULL * (a + b) / 2) / (n + PULL)
                side, edge, p = max((("YES", fair - a, fair), ("NO", b - fair, 1 - fair)), key=lambda x: x[1])
                if edge >= GAP:
                    out.append((edge, dict(ticker=m["ticker"], side=side, fair=round(p, 4), group=f"say:{e['event_ticker']}",
                                           why=f"'{word}' was said in {said} of {n} earlier events; the price says {round((a + b) * 50)}%.",
                                           evidence="Paper study: 5c+ gap, NO side, older part +11.0c a contract (n 46), newer part +3.5c (n 78, range -20% to +35%). Not proven: watched only.", fails=self.info["fails"])))
        return [s for _, s in sorted(out, key=lambda x: -x[0])[:TOP]]
