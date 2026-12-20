"""Data hub 04, Research galaxy (day-1220-hubs-events, owner 12-20: "make each one look better with more information").

    python -X utf8 tools/hubs/research_build.py        -> tools/web_public/nq/hubs/research.json   (offline, < 2 s)

The research memory in plain, public-safe words for the galaxy page (renaissance/hubs/brain.html):
  findings  one per research write-up (id = hid(file name), never the name itself) (research/writeups/*.md, read with tools/obsidian_brain.writeups: the same notes the galaxy's
            kgraph.json carries, keyed by the same id): its date, a verdict class (kept = passed the proof / adopted, testing =
            promising, still being checked, rejected = failed the proof, note = a finding or background), a title and one sentence.
  live      the ids of the findings behind the strategy that trades now, oldest first (the constellation line). The strategy is never
            named here: the page says "the live strategy".
  week      "learned this week": the findings of the last 7 days (write-ups + research lines of research/findings/LEDGER.md), else the
            newest few with "newest": true.
  counts, headline (one plain sentence for the shared strip).
Every text goes through scrub(): a strategy name becomes "the live strategy" / "the second strategy", a sentence with a $ amount, an
account word or another bot name is dropped, file paths / branches / parentheses are cut. A text that is empty after that is left out.
Run nightly by tools/hubs/nightly.py (step "datahubs"); checked by tests/test_research_build.py. Nothing here imports the bot.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import obsidian_brain as OB  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "research.json")
LEDGER = os.path.join(ROOT, "research", "findings", "LEDGER.md")
ET = ZoneInfo("America/New_York")
VCLASS = {"adopted": "kept", "adopt-candidate": "kept", "promising": "testing", "rejected": "rejected", "finding": "note", "info": "note",
          "research": "note"}
# a sentence is dropped when it carries any of these (the public hubs never show money, accounts or bot names)
DROP = re.compile(r"\$|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval(s|uation)?\b|\baccount|\bMFFU\b|\bLucid|\bTopstep|"
                  r"\bprop\b|\bfirm\b|\bBLITZ\b|\bRapid\b|\bEMA\b|\bK8\b|\bKalshi\b|\bbroker|\bpaper twin\b|\bowner\b|@|…|https?:|\bphrase\b|\barm(ed)?\b|"
                  r"\bbuilder\b|\bsim\b|\bcard\b|\bdecide\b|atlas|zlarior|blitz", re.I)
LIVE = re.compile(r"\bZlarior\s*\(LIT\)|\bZlarior\b|\bLIT\b", re.I)
SECOND = re.compile(r"\bATLAS\b", re.I)
STRAT_LIT = re.compile(OB.STRAT["lit"][1], re.I)
BOILER = re.compile(r"^(paper research only|nothing live chang|pre-registered|design committed|code\b|verdict\b|rules first|replays?\b)", re.I)
RESEARCHY = re.compile(r"edge tests?|\bstud(y|ies)\b|backtest|\btested\b|\bideas?\b|\brejected\b|\bhypothes|\bplacebo\b", re.I)
OPSY = re.compile(r"finder round|landing|truth_check|smoke|publish|watch run|helper|fixes\b|PC\b", re.I)


def scrub(text: str, n: int = 220) -> str:
    """Plain, public-safe text or ''. Strategy names -> plain words; a sentence with money / accounts / other names is dropped."""
    s = str(text or "")
    s = re.sub(r"\[\[([^\]|]+)\|?([^\]]*)\]\]", lambda m: m.group(2) or m.group(1), s)
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r"\([^()]*\)", "", s)
    s = re.sub(r"\([^()]*\)", "", s)                      # one nested level
    s = re.sub(r"\b[\w./-]+\.(py|md|json|csv|js|html|txt)\b", "", s)
    s = re.sub(r"\b(branch|commit)\s+[\w./-]+", "", s, flags=re.I)
    s = re.sub(r"\b[0-9a-f]{7,40}\b", "", s)
    s = re.sub(r"[*_#>|]+", " ", s)
    s = LIVE.sub("the live strategy", s)
    s = SECOND.sub("the second strategy", s)
    s = re.sub(r"\s*[:;,]\s*(?=\.)", "", s)
    s = re.sub(r"\.{2,}\s", " to ", s)
    s = re.sub(r"\s+", " ", s).strip(" -;,:")
    out = []
    for sen in re.split(r"(?<=[.!?])\s+|;\s+", s):
        sen = sen.strip(" -;,:")
        sen = re.sub(r"(\s*[,;:-]\s*){2,}", ", ", sen).strip(" ,")
        if len(sen) < 12 or DROP.search(sen) or len(re.findall(r"[A-Za-z]{3,}", sen)) < 3 or BOILER.match(sen):
            continue
        out.append(sen if re.search(r"[.!?]$", sen) else sen + ".")
        if sum(len(x) + 1 for x in out) >= n:
            break
    s = " ".join(out)
    if len(s) > n:
        cut = s[:n]
        k = max(cut.rfind(". "), cut.rfind("; "))
        s = cut[:k + 1] if k > 60 else cut.rsplit(" ", 1)[0] + "."
    s = re.sub(r"\s+([.,;:])", r"\1", s).strip()
    return s[:1].upper() + s[1:] if s else ""


def _title(x: str) -> str:
    t = re.sub(r"\([^()]*\)|`[^`]*`|[\"*_#]", "", str(x or ""))
    t = SECOND.sub("the second strategy", LIVE.sub("the live strategy", t))
    t = re.sub(r"\s+", " ", t).strip(" -;,:.")
    return "" if (len(t) < 4 or DROP.search(t)) else t[:1].upper() + t[1:80]


def title_of(w: dict) -> str:
    """The write-up's title (its first clause), else its file name in words; '' when neither may be shown."""
    t = _title(re.split(r" - |: ", w.get("title") or "")[0])
    if not t:
        stem = re.sub(r"[-_]?20\d\d-\d\d-\d\d[-_]?", " ", w.get("stem") or "")
        t = _title(re.sub(r"[-_]+", " ", stem).strip())
    return t


def hid(stem: str) -> str:
    """The public id of a write-up: FNV-1a 32-bit of its file name, hex (its name can carry a strategy name; the page hashes the
    galaxy's note names the same way to find the star)."""
    h = 0x811C9DC5
    for ch in str(stem):
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return format(h, "08x")


def findings(W: list) -> list:
    out = []
    for w in W:
        t = title_of(w)
        f = {"id": hid(w["stem"]), "d": w.get("date") or "", "v": VCLASS.get(w.get("verdict"), "note")}
        if t:
            f["t"] = t
        s = scrub(w.get("summary") or "")
        if s:
            f["s"] = s
        out.append(f)
    return out


def live_chain(W: list) -> list:
    """The findings behind the strategy that trades now: write-ups about it that passed (kept), title not about money / accounts."""
    rows = [w for w in W if (STRAT_LIT.search(w["stem"]) or STRAT_LIT.search(w.get("title") or "")) and VCLASS.get(w.get("verdict")) == "kept"
            and not DROP.search(w.get("title") or "") and w.get("date") and title_of(w)]
    rows.sort(key=lambda w: (w["date"], w["stem"]))
    return [hid(w["stem"]) for w in rows]


def ledger_items(path: str, today: dt.date, days: int = 7) -> list:
    """Research lines of the findings ledger from the last `days` days -> [{d, t, s, v}] (ops / money lines left out)."""
    try:
        with open(path, encoding="utf-8") as fh:
            md = fh.read()
    except OSError:
        return []
    out = []
    for ln in md.splitlines():
        ln = ln.strip()
        m = re.match(r"^(?:-|\|)\s*(?:(\d{4})-)?(\d{2})-(\d{2})\b(.*)$", ln)
        if not m:
            continue
        y = int(m.group(1) or today.year)
        try:
            d = dt.date(y, int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        if d > today:
            d = d.replace(year=y - 1)
        if not (today - dt.timedelta(days=days) < d <= today):
            continue
        body = re.sub(r"^\s*[\d:]+\s*(ET|UTC)?\s*", "", m.group(4)).strip(" |")
        if not RESEARCHY.search(body) or OPSY.search(body.split(":")[0]):
            continue
        head, _, rest = body.partition(":")
        t = scrub(head + ".", 70).rstrip(".")
        t = re.sub(r"^(NIGHT|DAY)\s+", "", t, flags=re.I)
        s = scrub(rest or body, 220)
        if not (t and s):
            continue
        v = "rejected" if re.search(r"REJECTED", body) else "kept" if re.search(r"\b(ADOPTED|KEPT|PASS(ED)?)\b", body) else "note"
        out.append({"d": d.isoformat(), "t": t[:1].upper() + t[1:], "s": s, "v": v})
    return out


def build(root: str = ROOT, now: dt.datetime | None = None, ledger: str = LEDGER) -> dict:
    now = now or dt.datetime.now(ET)
    today = now.date()
    W = OB.writeups(root)
    F = findings(W)
    counts = {k: sum(1 for f in F if f["v"] == k) for k in ("kept", "testing", "rejected", "note")}
    week = [{"id": f["id"], "d": f["d"], "t": f.get("t", ""), "s": f.get("s", ""), "v": f["v"]} for f in F
            if f.get("t") and f["d"] and (today - dt.timedelta(days=7)).isoformat() < f["d"] <= today.isoformat()]
    week += ledger_items(ledger, today)
    newest = False
    if not week:
        newest = True
        week = [{"id": f["id"], "d": f["d"], "t": f["t"], "s": f.get("s", ""), "v": f["v"]} for f in
                sorted([f for f in F if f.get("t") and f["d"]], key=lambda f: (f["d"], f["id"]), reverse=True)[:5]]
    if not newest and len(week) < 4:                  # top up with the newest write-ups (dated, so the page can say when)
        have = {w.get("id") for w in week}
        week += [{"id": f["id"], "d": f["d"], "t": f["t"], "s": f.get("s", ""), "v": f["v"], "older": True} for f in
                 sorted([f for f in F if f.get("t") and f["d"] and f["id"] not in have], key=lambda f: (f["d"], f["id"]), reverse=True)[:4 - len(week)]]
    week.sort(key=lambda x: (not x.get("older"), x["d"]), reverse=True)
    week = week[:8]
    live = live_chain(W)
    tested = counts["kept"] + counts["testing"] + counts["rejected"]
    head = (f"{len(F)} research write-ups: {counts['kept']} kept, {counts['rejected']} rejected, {counts['testing']} still being tested"
            + (f"; {tested and round(100 * counts['rejected'] / tested)}% of tested ideas failed the proof" if tested else "")
            + (f"; this week: {week[0]['t'].lower()}." if week and not newest else f"; newest: {week[0]['t']} ({week[0]['d']})." if week else "."))
    return {"id": "research", "title": "Research galaxy", "asof": now.strftime("%Y-%m-%dT%H:%M ET"), "headline": scrub(head, 300) or head,
            "counts": counts, "findings": F, "live": live, "week": week, "week_newest": newest,
            "note": "Kept = passed the proof (tested on one half of the data, checked on the other, costs in); testing = promising, still "
                    "being checked; rejected = failed the proof; note = a finding or background."}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    rec = build()
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=0, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    os.replace(tmp, a.out)
    print(f"research.json: {len(rec['findings'])} findings, {len(rec['live'])} on the live path, {len(rec['week'])} this week; " + rec["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
