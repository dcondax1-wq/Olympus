"""tools/update_gate.py news part (WORKLIST #15): a news-rule regression on a funded Rapid no longer reads SAME.
    python -X utf8 -m tests.test_update_gate_news [--quick]      (--quick skips c., the real worktree runs, ~1 min)
a. the repo calendar's Tier-1 days: CPI / jobs report / FOMC kept, PPI / ADP / medium dropped; past 4 + next 4 picked
b. compare_news + news_verdict: identical -> SAME; one answer changed -> HOLD; the candidate routing LIT or keeping ATLAS
   inside MFFU's -2/+2 min -> HOLD with the violation named; a candidate that raises -> ERROR; merge = the worse verdict
c. real worktrees (news only): HEAD vs HEAD -> SAME; a DELIBERATELY BROKEN news guard (NEWS_PRE_S / NEWS_POST_S 60 s, a
   dangling scratch commit, never a branch) -> HOLD with violations inside MFFU's window; a window that still covers MFFU's
   but moved (170 s before) -> HOLD on the differences alone; red team 2026-12-03: the LIT Rapid lane's NEWS FLAT removed (a held
   LIT trade rides through the release) -> HOLD naming it; a calendar refresh moving Dec 4 08:30 -> 08:45 -> HOLD that says
   "calendar changed: re-run after checking news days" (not a violation); D9: LIT holding only WINNERS through news -> HOLD;
   the news ban switched on in the eval stage -> HOLD; the worktree check looks only at this test's own scratch worktrees
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import update_gate as G  # noqa: E402

FAIL = []


def check(name, ok, info=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAIL.append(name)


def broken_commit(pre: int, post: int) -> str:
    """A dangling commit = HEAD with engine/multi_account's news window set to pre / post seconds (no branch, no push)."""
    return mutant_commit("engine/multi_account.py", r"^NEWS_PRE_S, NEWS_POST_S = \d+, \d+",
                         f"NEWS_PRE_S, NEWS_POST_S = {pre}, {post}", "broken news window")


def mutant_commit(rel: str, pattern: str, repl: str, msg: str) -> str:
    """A dangling commit = HEAD with one regex replacement in `rel` (no branch, no push)."""
    wt = tempfile.mkdtemp(prefix="gate_news_bad_")
    os.rmdir(wt)
    G.git("worktree", "add", "--detach", "--force", wt, "HEAD")
    try:
        p = os.path.join(wt, *rel.split("/"))
        s = open(p, encoding="utf-8").read()
        s2 = re.sub(pattern, repl, s, count=1, flags=re.M)
        assert s2 != s, f"{pattern!r} not found in {rel}"
        open(p, "w", encoding="utf-8").write(s2)
        env = {**os.environ, "GIT_AUTHOR_NAME": "gate-test", "GIT_AUTHOR_EMAIL": "gate@test", "GIT_COMMITTER_NAME": "gate-test",
               "GIT_COMMITTER_EMAIL": "gate@test"}
        subprocess.run(["git", "commit", "-q", "-am", f"test: {msg}"], cwd=wt, env=env, check=True)
        return G.git("rev-parse", "HEAD", cwd=wt)
    finally:
        G.git("worktree", "remove", "--force", wt, check=False)
        G.git("worktree", "prune", check=False)


def main(argv=None):
    quick = "--quick" in (argv or sys.argv[1:])
    cal = G.news_calendar()
    check("a. calendar: Nov 6 jobs, Nov 10 CPI, Nov 18 FOMC minutes, Dec 9 FOMC (14:00 + 14:30) are Tier-1",
          all(d in cal for d in ("2026-11-06", "2026-11-10", "2026-11-18", "2026-12-09")) and len(cal["2026-12-09"]) == 2, list(cal)[-8:])
    check("a. calendar: PPI (Nov 13), ADP (Nov 4), GDP / PCE (Nov 25) are not Tier-1",
          not any(d in cal for d in ("2026-11-13", "2026-11-04", "2026-11-25")))
    nd = G.news_days(cal, "2026-12-03")
    check("a. the last 4 + the next 4 real news days around Dec 3", nd[:4] == sorted(nd[:4]) and nd[3] <= "2026-12-03" < nd[4]
          and nd[4:6] == ["2026-12-04", "2026-12-09"] and len(nd) <= 8, nd)

    rel = cal["2026-11-06"][0]
    pt = lambda blk: {"lit_in_news": rel if blk else None, "lit_news_block": blk, "atlas_news_at": rel if blk else None,
                      "atlas_news_guard": blk}
    rt = lambda inside: {"lit_routed": not inside, "atlas_news_flat": inside, "lit_news_flat": inside, "lit_flat_long_win": inside}
    base = {"releases": {"2026-11-06": [rel]}, "errors": 0,
            "points": {str(rel - 300): pt(False), str(rel - 60): pt(True)},
            "route": {str(rel - 300): rt(False), str(rel + 60): rt(True)}}
    same = G.compare_news(base, base, cal)
    check("b. identical -> SAME", G.news_verdict(same)[0] == "SAME" and not same["diffs"], G.news_verdict(same))
    moved = {**base, "points": {**base["points"], str(rel - 300): pt(True)}}
    mv = G.news_verdict(G.compare_news(base, moved, cal))
    check("b. one answer differs (outside MFFU's window) -> HOLD on the difference", mv[:2] == ("HOLD", 2) and "differ" in mv[2], mv)
    leak = {**base, "route": {**base["route"], str(rel + 60): rt(False)}}
    lc = G.compare_news(base, leak, cal)
    lv = G.news_verdict(lc)
    check("b. the candidate routes LIT / keeps ATLAS 1 min after the release -> HOLD, violation named",
          lv[:2] == ("HOLD", 2) and "inside MFFU" in lv[2] and lc["violations"][0]["what"] == "LIT entry routed", (lv, lc["violations"]))
    both_bad = G.compare_news(leak, leak, cal)
    check("b. a base that is ALSO broken does not excuse the candidate (absolute rule)", G.news_verdict(both_bad)[0] == "HOLD")
    boom = G.compare_news(base, {**base, "errors": 3}, cal)
    check("b. the candidate's probe raises -> ERROR", G.news_verdict(boom)[:2] == ("ERROR", 1))
    m = G.merge_verdicts(("SAME", 0, "bars same"), ("HOLD", 2, "news differs"))
    check("b. merge: bars SAME + news HOLD -> HOLD exit 2", m[:2] == ("HOLD", 2) and "news differs" in m[2], m)
    check("b. merge: bars EXPLAINED + news SAME -> EXPLAINED", G.merge_verdicts(("EXPLAINED", 0, "x"), ("SAME", 0, "y"))[0] == "EXPLAINED")
    check("b. merge: news not run -> the bars verdict", G.merge_verdicts(("SAME", 0, "x"), None) == ("SAME", 0, "x"))

    if quick:
        print("  (c. skipped: --quick)")
    else:
        before_mine = sorted(ln for ln in G.git("worktree", "list").splitlines() if "update_gate_" in ln or "gate_news_bad_" in ln)
        r = G.run_gate("HEAD", "HEAD", bars=False, news_today="2026-12-03")
        n = r.get("news") or {}
        check(f"c. HEAD vs HEAD, news only: SAME ({r.get('why')})", r.get("verdict") == "SAME" and n.get("verdict") == "SAME"
              and n.get("probes", 0) > 500 and n.get("releases", 0) >= 6, str(r)[:500])
        bad = broken_commit(60, 60)
        rb = G.run_gate("HEAD", bad, bars=False, news_today="2026-12-03")
        nb = rb.get("news") or {}
        check("c. a deliberately broken news guard (60 s / 60 s) -> HOLD, exit 2, entries inside MFFU's -2/+2 min named",
              rb.get("verdict") == "HOLD" and rb.get("exit") == 2 and len(nb.get("violations") or []) > 0
              and any("LIT entry routed" in v["what"] for v in nb["violations"]), str(rb)[:600])
        shift = broken_commit(170, 150)
        rs = G.run_gate("HEAD", shift, bars=False, news_today="2026-12-03")
        ns = rs.get("news") or {}
        check("c. a moved window that still covers MFFU's (170 s) -> HOLD on the differences, no violation",
              rs.get("verdict") == "HOLD" and ns.get("diffs") and not ns.get("violations"), str(rs)[:600])
        nolit = mutant_commit("engine/multi_account.py",
                              r"(if self\.open_t is not None and self\.open_t not in self\.flattened and )self\.in_news\(now\) is not None:",
                              r"\1False and self.in_news(now) is not None:", "LIT lane NEWS FLAT removed")
        rl = G.run_gate("HEAD", nolit, bars=False, news_today="2026-12-03")
        nl = rl.get("news") or {}
        check("c. red team mutant: the LIT Rapid lane's NEWS FLAT removed (a held trade rides through CPI) -> HOLD, named",
              rl.get("verdict") == "HOLD" and any("LIT position held" in v["what"] for v in nl.get("violations") or []), str(rl)[:600])
        moved = mutant_commit("data/news/events.csv", r"^2026-12-04,08:30,", "2026-12-04,08:45,", "calendar refresh moves Dec 4 jobs")
        rc = G.run_gate("HEAD", moved, bars=False, news_today="2026-12-03")
        ncc = rc.get("news") or {}
        check("c. a calendar refresh that moves a probed release -> HOLD 'calendar changed: re-run after checking news days', no violation",
              rc.get("verdict") == "HOLD" and ncc.get("calendar_changed") == ["2026-12-04"] and not ncc.get("violations")
              and "calendar changed: re-run after checking news days (2026-12-04" in rc.get("why", ""), str(rc)[:600])
        win = mutant_commit("engine/multi_account.py",
                            r"(if self\.open_t is not None and self\.open_t not in self\.flattened and self\.in_news\(now\) is not None)(:)",
                            r"\1 and (self._mark_pnl(pos, st) or 0) <= 0\2", "LIT holds WINNERS through news")
        rw = G.run_gate("HEAD", win, bars=False, news_today="2026-12-03")
        nw = rw.get("news") or {}
        check("c. D9 mutant: LIT keeps WINNING trades through the release -> HOLD, the winning long / short named",
              rw.get("verdict") == "HOLD" and any("long_win" in v["what"] and "short_win" in v["what"] and "long_loss" not in v["what"]
                                                  for v in nw.get("violations") or []), str(rw)[:600])
        evm = mutant_commit("engine/multi_account.py", r'or \(nb == "funded" and self\.mode == "funded"\)', 'or nb == "funded"',
                            "news ban in the eval too")
        re_ = G.run_gate("HEAD", evm, bars=False, news_today="2026-12-03")
        ne = re_.get("news") or {}
        check("c. D9 mutant: the news ban switched on in the EVAL stage (multi_account.news_on) -> HOLD on eval differences",
              re_.get("verdict") == "HOLD" and any("eval_lit" in d["what"] for d in ne.get("diffs") or []), str(re_)[:600])
        mine = lambda: sorted(ln for ln in G.git("worktree", "list").splitlines() if "update_gate_" in ln or "gate_news_bad_" in ln)
        check("c. the scratch worktrees this test made are removed (others ignored)", mine() == before_mine, mine())
    print(f"\n{'ALL OK' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
