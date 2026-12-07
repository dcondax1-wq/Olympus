"""OF BACKFILL, the cloud half (night-of-backfill 2026-11-27): ask the PC for every order-flow summary day the cloud does not hold
yet, collect the pages, verify them, keep them for good. PC half + the quota math: engine/ofbackfill.py.

    python tools/of_backfill.py                 # restore the store, ask ("bf" + what we hold), wait up to 25 min, save the store
    python tools/of_backfill.py --wait 0        # only ask (a later run collects: the ask is remembered for 3 h)
    python tools/of_backfill.py --push          # ... and commit the store to branch `of-store` (tools/learn_night step 'backfill')
    python tools/of_backfill.py --status        # what we hold, what the PC said it holds, the last pages
    python tools/of_backfill.py --restore-only  # only unpack branch `of-store` into data/pc_days (any session, before research)
    python tools/of_backfill.py --harvest --push # day-335-ofyear: NO ask, only collect the signed pages on the topic (polls are
                                                # free) + push the store; run it within 3 h after the PC's last call (below)

day-335-ofyear 2026-12-01 (why the year never came, engine/ofbackfill LAST CALL): the PC now keeps the newest "bf" ask as a
STANDING ORDER (8 days) and sends its pages in the LAST HOUR before ntfy's own reset (the day's unused messages), flat only. So:
  * one ask a week is enough (an ask costs the CLOUD's ntfy message: the cloud's shared address can be out of them; then the
    ask fails but the harvest still runs);
  * ANY signed "bf" page on the topic is collected (whoever asked: the PC's signature + sha256 decide), so a harvest needs no ask;
  * the PC's pages name its ntfy reset ("nr") and a held line its last-call window ("lcw"); --status prints them;
  * the store's remote is the Olympus repo (by URL), never a clone's other `origin`; restore also seeds the 53 days of branch
    of-days (research/orderflow/real_days), so the first ask does not ask for them again.

Why a store: data/pc_days/ is gitignored and every cloud session starts empty, so the year would have to cross ntfy again each
time. The store = one engine/ofpack file a month (data/of_store/<YYYY-MM>.ofp, ~2 MB a month, lossless, sha256 per file) on its
own data branch `of-store` of this repo (never pc / main: no code there, the PC never pulls it). wave-ofgit 2026-12-02: once the
owner switches it on (`python -X utf8 -m engine.ofgitpush --signin` on the PC), the PC ALSO pushes its summary months here every
night after 17:02 ET when flat (engine/ofgitpush: same layout, merged, signed per month); restore checks the PC's signature and
push keeps the months it does not hold, so both writers can share the branch.
A page is accepted only when: it answers OUR ask id, the PC signed its meta (engine/datafeed.parse_answer, pinned key), the
download has the announced size + sha256, every file inside has its own sha256 (engine/ofpack), every path is a known order-flow
day file (engine/datafeed.DAY_FILE via datafeed.extract). Research data only: never trades, never touches a live file.
Tests: python -X utf8 -m tests.test_of_backfill (fake ntfy + a fake git remote, no network).
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "data", "pc_days")              # gitignored (tools/data_pull.OUT)
STORE = os.path.join(ROOT, "data", "of_store")           # gitignored; its copy lives on branch BRANCH
BRANCH = "of-store"
TIP = "refs/ofstore/tip"                                 # our local copy of the branch tip (any remote name / path)
REMOTE = "https://github.com/dcondax1-wq/Olympus"        # day-335-ofyear: the one home (CLAUDE.md); was `origin` = an old repo here
SEED_BRANCH, SEED_TIP, SEED_DIR = "of-days", "refs/ofstore/seed", "research/orderflow/real_days"
_SEED_FILE = re.compile(r"^NQ_(?:bars5m|fp5m|depth5m)\.csv\.gz$|^NQ_meta\.json$")
MARK = "_bf_ask.json"
ASK_TTL_S = 3 * 3600                                      # an ask is reused this long (its pages are kept 3 h on ntfy)
WAIT_MIN = 25.0
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def say(msg: str) -> None:
    print(msg, flush=True)


def of_days(out_dir: str = OUT) -> list:
    try:
        return sorted(d for d in os.listdir(out_dir) if _DAY.match(d) and os.path.exists(os.path.join(out_dir, d, "of", "NQ_meta.json")))
    except OSError:
        return []


# ------------------------------------------------------------------------------------------------ one page -> data/pc_days
def extract_bf(blob: bytes, out_dir: str) -> list:
    """An "ofp1" page -> out_dir/<day>/of/* via engine/datafeed.extract (its name / manifest / size rules). Each day's
    of/manifest.json is rewritten with the sha256 of the files as written (the content itself was checked by engine/ofpack).
    -> [(day, partial)]. Raises ValueError (nothing written) on any bad file."""
    from engine import datafeed as DF, ofpack
    files = ofpack.unpack(blob)
    days = {}
    for p in files:
        m = DF.DAY_FILE.match(p)
        if not m or not m.group(2).startswith("of/"):
            raise ValueError(f"unexpected file in the page: {p[:80]}")
        days.setdefault(m.group(1), []).append(p)
    import hashlib
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for d, ps in sorted(days.items()):
            mp = f"days/{d}/of/manifest.json"
            if mp not in files:
                raise ValueError(f"{d}: no manifest in the page")
            try:
                man = json.loads(files[mp].decode("utf-8"))
            except ValueError:
                raise ValueError(f"{d}: the manifest is not JSON") from None
            if not isinstance(man, dict) or man.get("day") != d:
                raise ValueError(f"{d}: the manifest names another day")
            man["files"] = {p.split("/", 2)[2]: {"bytes": len(files[p]), "sha256": hashlib.sha256(files[p]).hexdigest()}
                            for p in ps if p != mp}
            man["via"] = "bf"
            for p in sorted(ps):
                z.writestr(p, json.dumps(man, indent=1, sort_keys=True).encode("utf-8") if p == mp else files[p])
    return DF.extract(buf.getvalue(), out_dir)


# ------------------------------------------------------------------------------------------------ the store (branch of-store)
def _git(args, cwd=ROOT, env=None, inp=None, timeout=300):
    r = subprocess.run(["git", *args], cwd=cwd, env={**os.environ, **(env or {})}, input=inp, capture_output=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def remote_for(repo: str = ROOT) -> str:
    """The git remote NAME whose URL is the Olympus repo, else the Olympus URL itself (never another repo's `origin`)."""
    try:
        c, o, _e = _git(["remote", "-v"], cwd=repo)
        for ln in o.decode("utf-8", "replace").splitlines():
            parts = ln.split()
            if len(parts) >= 2 and re.search(r"github\.com[/:]dcondax1-wq/olympus(?:\.git)?/?$", parts[1], re.I):
                return parts[0]
    except Exception:  # noqa: BLE001
        pass
    return REMOTE


def seed(out_dir: str = OUT, remote: str | None = None, repo: str = ROOT) -> int:
    """The 53 real order-flow days of branch of-days (research/orderflow/real_days/<day>/) -> out_dir/<day>/of/ for days not held.
    -> days written. Never raises."""
    n = 0
    try:
        import tarfile
        remote = remote or remote_for(repo)
        c, _o, _e = _git(["fetch", "-q", "--depth", "1", remote, f"+refs/heads/{SEED_BRANCH}:{SEED_TIP}"], cwd=repo)
        if c != 0:
            return 0
        c, tb, _e = _git(["archive", SEED_TIP, SEED_DIR], cwd=repo)
        if c != 0:
            return 0
        have = set(of_days(out_dir))
        got = {}
        with tarfile.open(fileobj=io.BytesIO(tb)) as tf:
            for m in tf.getmembers():
                parts = m.name.split("/")
                if m.isfile() and len(parts) == 5 and _DAY.match(parts[3]) and _SEED_FILE.match(parts[4]) and parts[3] not in have:
                    got.setdefault(parts[3], {})[parts[4]] = tf.extractfile(m).read()
        for d, fs in sorted(got.items()):
            if not all(f in fs for f in ("NQ_bars5m.csv.gz", "NQ_fp5m.csv.gz", "NQ_meta.json")):
                continue
            base = os.path.join(out_dir, d, "of")
            os.makedirs(base, exist_ok=True)
            for f, b in fs.items():
                with open(os.path.join(base, f), "wb") as fh:
                    fh.write(b)
            n += 1
    except Exception:  # noqa: BLE001
        pass
    return n


def save(out_dir: str = OUT, store: str = STORE) -> list:
    """Pack every order-flow day of out_dir into store/<YYYY-MM>.ofp (only months whose days changed). -> months written."""
    from engine import ofpack
    os.makedirs(store, exist_ok=True)
    idx_p = os.path.join(store, "index.json")
    try:
        idx = json.load(open(idx_p, encoding="utf-8"))
    except (OSError, ValueError):
        idx = {}
    months = {}
    for d in of_days(out_dir):
        months.setdefault(d[:7], []).append(d)
    wrote = []
    for mo, ds in sorted(months.items()):
        files = {}
        for d in ds:
            base = os.path.join(out_dir, d, "of")
            for f in sorted(os.listdir(base)):
                if f.endswith((".csv.gz", ".json", ".json.gz")):
                    files[f"days/{d}/of/{f}"] = open(os.path.join(base, f), "rb").read()
            mp = f"days/{d}/of/manifest.json"
            if mp not in files:                                  # a day pulled the old way may have none: one is made here
                files[mp] = json.dumps({"v": 1, "day": d, "kind": "of", "partial": False, "via": "store"}, sort_keys=True).encode()
        import hashlib
        sig = hashlib.sha256(json.dumps({p: hashlib.sha256(b).hexdigest() for p, b in files.items() if not p.endswith("manifest.json")},
                                        sort_keys=True).encode()).hexdigest()
        if (idx.get(mo) or {}).get("sig") == sig and os.path.exists(os.path.join(store, f"{mo}.ofp")):
            continue
        blob = ofpack.pack(files)
        with open(os.path.join(store, f"{mo}.ofp.tmp"), "wb") as fh:
            fh.write(blob)
        os.replace(os.path.join(store, f"{mo}.ofp.tmp"), os.path.join(store, f"{mo}.ofp"))
        idx[mo] = {"sig": sig, "days": len(ds), "first": ds[0], "last": ds[-1], "bytes": len(blob)}
        wrote.append(mo)
    idx["_total"] = {"days": sum(v["days"] for k, v in idx.items() if not k.startswith("_")), "t": int(time.time())}
    json.dump(idx, open(idx_p, "w", encoding="utf-8"), indent=1, sort_keys=True)
    return wrote


def _pinned_vk():
    try:
        from engine import datafeed as DF
        return DF._pinned_vk()
    except Exception:  # noqa: BLE001
        return None


def restore(out_dir: str = OUT, store: str = STORE, remote: str | None = None, repo: str = ROOT, vk="pinned") -> int:
    """git fetch <remote> of-store -> store/ (its files) -> unpack the days out_dir lacks. -> days written. Never raises.
    wave-ofgit: the PC itself now pushes months too (engine/ofgitpush); a month whose index entry carries the PC's "pcsig" is
    used only when that signature (pinned key, vk) and the file's sha256 / size match (engine/ofgitpush.verify_month)."""
    n = 0
    remote = remote or remote_for(repo)
    vk = _pinned_vk() if vk == "pinned" else vk
    try:
        c, _o, _e = _git(["fetch", "-q", "--depth", "1", remote, f"+refs/heads/{BRANCH}:{TIP}"], cwd=repo)
        if c == 0:
            c, o, _e = _git(["ls-tree", "--name-only", TIP], cwd=repo)
            os.makedirs(store, exist_ok=True)
            c3, ib, _e3 = _git(["show", f"{TIP}:index.json"], cwd=repo)
            try:
                bidx = json.loads(ib.decode("utf-8")) if c3 == 0 else {}
            except ValueError:
                bidx = {}
            bidx = bidx if isinstance(bidx, dict) else {}
            from engine.ofgitpush import verify_month
            for name in o.decode().split():
                if re.fullmatch(r"\d{4}-\d{2}\.ofp", name):
                    c2, b, _e2 = _git(["show", f"{TIP}:{name}"], cwd=repo)
                    if c2 != 0:
                        continue
                    ok, why = verify_month(name, b, bidx.get(name[:7]), vk)
                    if not ok:
                        say(f"  store file {name} NOT used: {why}")
                        bidx.pop(name[:7], None)
                        continue
                    with open(os.path.join(store, name), "wb") as fh:
                        fh.write(b)
            if bidx:
                try:
                    lidx = json.load(open(os.path.join(store, "index.json"), encoding="utf-8"))
                except (OSError, ValueError):
                    lidx = {}
                lidx = {**(lidx if isinstance(lidx, dict) else {}), **bidx}
                json.dump(lidx, open(os.path.join(store, "index.json"), "w", encoding="utf-8"), indent=1, sort_keys=True)
    except Exception:  # noqa: BLE001
        pass
    have = set(of_days(out_dir))
    try:
        names = sorted(f for f in os.listdir(store) if f.endswith(".ofp"))
    except OSError:
        names = []
    for f in names:
        try:
            blob = open(os.path.join(store, f), "rb").read()
            from engine import ofpack
            days = {p.split("/")[1] for p in ofpack.unpack(blob)}
            if days - have:
                n += len([d for d, _p in extract_bf(blob, out_dir) if d not in have])
        except (OSError, ValueError) as e:
            say(f"  store file {f} not usable: {e}")
    return n


def push(store: str = STORE, remote: str | None = None, repo: str = ROOT, tries: int = 4, sleep=None) -> tuple:
    """Commit store/*.ofp + index.json as the next commit of branch of-store and push it (a temp index: the work tree and the
    current branch are never touched). -> (ok, why)."""
    sleep = sleep or time.sleep
    remote = remote or remote_for(repo)
    try:
        files = sorted(f for f in os.listdir(store) if f.endswith(".ofp") or f == "index.json")
    except OSError:
        files = []
    if not files:
        return False, "the store is empty"
    with tempfile.TemporaryDirectory() as td:
        env = {"GIT_INDEX_FILE": os.path.join(td, "index"), "GIT_AUTHOR_NAME": "Claude", "GIT_AUTHOR_EMAIL": "noreply@anthropic.com",
               "GIT_COMMITTER_NAME": "Claude", "GIT_COMMITTER_EMAIL": "noreply@anthropic.com"}
        _git(["fetch", "-q", "--depth", "1", remote, f"+refs/heads/{BRANCH}:{TIP}"], cwd=repo)
        c, parent, _e = _git(["rev-parse", "-q", "--verify", f"{TIP}^{{commit}}"], cwd=repo)
        parent = parent.decode().strip() if c == 0 else ""
        if parent:                                       # wave-ofgit: the PC pushes months too; keep what we do not hold
            _git(["read-tree", parent], cwd=repo, env=env)
            c, ib, _e = _git(["show", f"{parent}:index.json"], cwd=repo)
            try:
                bidx = json.loads(ib.decode("utf-8")) if c == 0 else {}
                lp = os.path.join(store, "index.json")
                lidx = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
                extra = {k: v for k, v in (bidx or {}).items() if not k.startswith("_") and k not in lidx}
                if extra:
                    lidx.update(extra)
                    lidx["_total"] = {"days": sum(int((v or {}).get("days") or 0) for k, v in lidx.items() if not k.startswith("_")),
                                      "t": int(time.time())}
                    json.dump(lidx, open(lp, "w", encoding="utf-8"), indent=1, sort_keys=True)
                    files = sorted(set(files) | {"index.json"})
            except (ValueError, OSError, AttributeError):
                pass
        for f in files:
            c, h, e = _git(["hash-object", "-w", os.path.join(store, f)], cwd=repo)
            if c:
                return False, f"hash-object: {e.decode()[:120]}"
            c, _o, e = _git(["update-index", "--add", "--cacheinfo", f"100644,{h.decode().strip()},{f}"], cwd=repo, env=env)
            if c:
                return False, f"update-index: {e.decode()[:120]}"
        c, tree, e = _git(["write-tree"], cwd=repo, env=env)
        if c:
            return False, f"write-tree: {e.decode()[:120]}"
        tree = tree.decode().strip()
        if parent:
            c, ptree, _e = _git(["rev-parse", f"{parent}^{{tree}}"], cwd=repo)
            if c == 0 and ptree.decode().strip() == tree:
                return True, "unchanged"
        try:
            idx = json.load(open(os.path.join(store, "index.json"), encoding="utf-8"))
            tot = (idx.get("_total") or {}).get("days")
        except (OSError, ValueError):
            tot = "?"
        msg = f"of-store: {tot} order-flow summary days (tools/of_backfill.py)\n".encode()
        c, commit, e = _git(["commit-tree", tree, *(["-p", parent] if parent else [])], cwd=repo, env=env, inp=msg)
        if c:
            return False, f"commit-tree: {e.decode()[:120]}"
        commit = commit.decode().strip()
        why = ""
        for k in range(tries):
            c, _o, e = _git(["push", "-q", remote, f"{commit}:refs/heads/{BRANCH}"], cwd=repo)
            if c == 0:
                return True, commit[:9]
            why = e.decode()[:160]
            sleep(2 ** (k + 1))
        return False, f"push failed: {why}"


# ------------------------------------------------------------------------------------------------ ask + collect
def _mark(out_dir):
    try:
        return json.load(open(os.path.join(out_dir, MARK), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ask_and_collect(out_dir: str = OUT, wait_min: float = WAIT_MIN, pages: int = 12, sleep=None, now_fn=None, ask: bool = True) -> dict:
    """Post ONE "bf" ask (or reuse the one out < 3 h; ask=False: none, the harvest only), collect EVERY signed "bf" page on the topic
    (whoever asked: day-335-ofyear, the PC's standing order answers asks of other sessions too), extract each. -> summary dict."""
    from engine import datafeed as DF, ofbackfill as BF
    sleep = sleep or time.sleep
    now_fn = now_fn or time.time
    os.makedirs(out_dir, exist_ok=True)
    have = of_days(out_dir)
    mk = _mark(out_dir)
    res = {"before": len(have), "pages": 0, "got": [], "pc": None, "held": None, "rid": None, "nr": mk.get("nr"), "lcw": mk.get("lcw")}
    rid, t0 = mk.get("rid"), int(mk.get("t") or 0)
    if not ask:
        say("Harvest only: no ask (the PC's standing order sends in the hour before its ntfy reset).")
    elif rid and now_fn() - float(t0 or 0) < ASK_TTL_S:
        say(f"The backfill ask {rid} is still out ({int((now_fn() - t0) // 60)} min old): collecting its pages.")
    else:
        rid, t0 = "bf" + secrets.token_hex(4), int(now_fn())
        since = (dt.date.today() - dt.timedelta(days=DF.DAYS_BACK_OF - 5)).isoformat()
        extra = {**BF.have_bitmap(have), "pages": int(pages)}
        ok, why = DF.post_request(rid, since, t0, what="bf", extra=extra)
        if ok:
            say(f"Asked the PC for every order-flow day we do not hold ({len(have)} here; request {rid}).")
        else:                                           # the cloud's shared ntfy address can be out of messages: harvest anyway
            res["ask_failed"] = f"could not ask the PC: {why}"
            say(res["ask_failed"] + " (the PC's standing order from an earlier ask still sends; harvesting what is on the topic)")
            rid, t0 = None, 0
    if rid:
        json.dump({**mk, "rid": rid, "t": t0, "have": len(have)}, open(os.path.join(out_dir, MARK), "w", encoding="utf-8"))
    res["rid"] = rid
    base, topic = DF.feed_cfg()
    seen = set(mk.get("seen") or [])
    end = now_fn() + 60.0 * wait_min
    while True:
        ok, msgs = DF.poll(base, topic, "12h")
        now = int(now_fn())
        done = False
        for m in msgs if ok else []:
            x = DF.parse_answer(m, now, base)
            if not x or x.get("what") != "bf":
                continue
            ours = bool(rid) and (x.get("req") == rid or rid in (x.get("also") or []))
            if x.get("nr"):
                res["nr"] = int(DF._num(x.get("nr")))
            if x.get("lcw"):
                res["lcw"] = x.get("lcw")
            if x.get("mid") in seen:
                continue
            seen.add(x.get("mid"))
            res["pc"] = x.get("pc") or res["pc"]
            if x.get("days"):
                try:
                    from tools.data_pull import fetch_bundle
                    wrote = extract_bf(fetch_bundle(x), out_dir)
                    res["pages"] += 1
                    res["got"] += [d for d, _p in wrote]
                    say(f"  page {x.get('page')}{' (last call)' if x.get('lc') else ''}: {len(wrote)} days {x.get('from')} .. "
                        f"{x.get('to')} ({int(x.get('bytes') or 0):,} B, x{x.get('ratio')} of gzip; messages free after it ~{x.get('left')})")
                except (ValueError, OSError) as e:
                    say(f"  page {x.get('page')} not usable: {e}")
            if ours and x.get("held"):
                res["held"] = x["held"]
            if ours and (not x.get("more") or x.get("more_tomorrow") or (not x.get("days") and x.get("held"))):
                done = True
                res["more"] = bool(x.get("more"))
        try:
            mk = {**_mark(out_dir), **({"rid": rid, "t": t0} if rid else {}), "seen": sorted(s_ for s_ in seen if s_)[-300:],
                  "nr": res.get("nr"), "lcw": res.get("lcw")}
            json.dump(mk, open(os.path.join(out_dir, MARK), "w", encoding="utf-8"))
        except OSError:
            pass
        if done or now_fn() >= end or wait_min <= 0:
            break
        sleep(20)
    res["after"] = len(of_days(out_dir))
    return res


def next_utc_midnight(now=None) -> int:
    """ntfy.sh's anonymous daily message count resets at 00:00 UTC (measured 2026-11-27, engine/ofbackfill): the next one."""
    n = dt.datetime.fromtimestamp(int(now if now is not None else time.time()), dt.timezone.utc)
    return int((n.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(days=1)).timestamp())


def lastcall_line(nr, now=None) -> str:
    """When the PC's standing order sends (the hour before its ntfy reset) and until when to harvest (pages live 3 h).
    night-of 2026-12-07: a fresh cloud session never holds the PC's "nr" (it lives in this session's gitignored mark file), so it
    always printed "not known yet"; without it the window is the documented 00:00 UTC reset, marked "estimated"."""
    est = not nr
    if est:
        nr = next_utc_midnight(now)
    try:
        from zoneinfo import ZoneInfo
        et = ZoneInfo("America/New_York")
        r = dt.datetime.fromtimestamp(int(nr), et)
        a = r - dt.timedelta(hours=1)
        z = r + dt.timedelta(hours=2)
        return (f"the PC's ntfy day resets {r:%a %H:%M} ET{' (estimated: 00:00 UTC; no page from the PC yet)' if est else ''}: "
                f"its pages go {a:%H:%M}-{r:%H:%M} ET (flat only); harvest by {z:%H:%M} ET (tools/of_backfill.py --harvest --push)")
    except (TypeError, ValueError, OSError):
        return "the PC's ntfy reset is not known yet (it comes with its first page)"


OWNER_LINE = "python -X utf8 -m engine.ofgitpush --signin"


def diagnose(remote: str = REMOTE, feed=None, ls_remote=None, poll=None) -> dict:
    """night-of 2026-12-07: WHY no order-flow day reaches the cloud, from the cloud's side (read only, no ask, no message):
    the git road (does branch of-store exist on the Olympus repo = has the PC ever pushed), the ntfy road (signed "bf" pages /
    "held" lines on the data topic in ntfy's 12 h cache), what the PC holds (its status post "tr" block: tick days) and its own
    drive-stack verdict ("ods", engine/of_drivestack). -> {"git", "ntfy", "pc", "ods", "blocker", "owner"}. Never raises."""
    out = {"git": None, "ntfy": None, "pc": None, "ods": None}
    try:
        c, o, _e = (ls_remote or (lambda: _git(["ls-remote", remote, f"refs/heads/{BRANCH}", f"refs/heads/{SEED_BRANCH}"], timeout=60)))()
        heads = o.decode("utf-8", "replace") if isinstance(o, bytes) else str(o)
        out["git"] = {"reached": c == 0, "of_store": f"refs/heads/{BRANCH}" in heads, "of_days": f"refs/heads/{SEED_BRANCH}" in heads}
    except Exception as e:  # noqa: BLE001
        out["git"] = {"reached": False, "error": e.__class__.__name__}
    try:
        from engine import datafeed as DF
        base, topic = DF.feed_cfg()
        ok, msgs = (poll or (lambda: DF.poll(base, topic, "12h")))()
        bf = held = asks = 0
        for m in msgs if ok else []:
            x = DF.parse_answer(m, int(time.time()), base)
            if x and x.get("what") == "bf":
                bf += 1 if x.get("days") else 0
                held += 0 if x.get("days") else 1
            elif '"bf"' in str(m.get("message") or ""):
                asks += 1
        out["ntfy"] = {"reached": bool(ok), "messages_12h": len(msgs) if ok else None, "bf_pages": bf, "held_lines": held, "asks": asks}
    except Exception as e:  # noqa: BLE001
        out["ntfy"] = {"reached": False, "error": e.__class__.__name__}
    try:
        if feed is None:
            from tools import board as BD
            feed = BD.fetch_lite() or {}
        x = feed.get("x") if isinstance(feed.get("x"), dict) else feed
        tr, ods = x.get("tr") if isinstance(x.get("tr"), dict) else None, x.get("ods") if isinstance(x.get("ods"), dict) else None
        out["pc"] = {"tick_days": tr.get("d"), "oldest": tr.get("o"), "newest": tr.get("l"), "backfill": tr.get("bf")} if tr else None
        out["ods"] = ods
    except Exception as e:  # noqa: BLE001
        out["pc"] = {"error": e.__class__.__name__}
    g, n = out["git"] or {}, out["ntfy"] or {}
    if g.get("of_store"):
        out["blocker"] = "none on the git road: branch of-store exists (python tools/of_oos_night.py --pull --force)"
        out["owner"] = None
    else:
        out["blocker"] = ("PC side: the PC has never pushed (no branch of-store on the Olympus repo: its git road is OFF until the owner's "
                          "one-time GitHub sign-in), and the ntfy road sent " + (f"{n.get('bf_pages')} page(s)" if n.get("reached") else "nothing we could see")
                          + " in ntfy's 12 h cache (its daily 250 messages are used up by the status posts; the PC is off on weekends, "
                          "when the budget would be free)")
        out["owner"] = OWNER_LINE + "   (on the PC, in the Olympus folder, in the evening when the bot is flat)"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Backfill the PC's order-flow summary year into the cloud (engine/ofbackfill.py)")
    ap.add_argument("--wait", type=float, default=WAIT_MIN, help="minutes to wait for the pages (0 = only ask)")
    ap.add_argument("--pages", type=int, default=12)
    ap.add_argument("--push", action="store_true", help="commit the store to branch of-store")
    ap.add_argument("--restore-only", action="store_true")
    ap.add_argument("--no-restore", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--harvest", action="store_true", help="no ask: only collect the signed pages on the topic (day-335-ofyear)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--store", default=STORE)
    a = ap.parse_args(argv)
    if a.status:
        ds = of_days(a.out)
        mk = _mark(a.out)
        say(json.dumps({"days_here": len(ds), "first": ds[0] if ds else None, "last": ds[-1] if ds else None,
                        "ask": {k: v for k, v in mk.items() if k != "seen"}, "last_call": lastcall_line(mk.get("nr")),
                        "diagnosis": diagnose()}, indent=1, default=str))
        return 0
    if not a.no_restore:
        n = restore(a.out, a.store)
        k = seed(a.out)
        say(f"store: {n} day(s) restored from branch {BRANCH}, {k} seeded from branch {SEED_BRANCH}; "
            f"{len(of_days(a.out))} order-flow days here")
    if a.restore_only:
        return 0
    r = ask_and_collect(a.out, a.wait, a.pages, ask=not a.harvest)
    wrote = save(a.out, a.store) if r["got"] else []
    pc = r.get("pc") or {}
    say(f"backfill: {r['before']} -> {r.get('after', r['before'])} days here (+{len(set(r['got']))} in {r['pages']} page(s)); "
        f"the PC holds {pc.get('of_days', '?')} summary days (oldest {pc.get('of_oldest', '?')}), "
        f"{pc.get('tick_days', '?')} tick days (oldest {pc.get('tick_oldest', '?')})"
        + (f"; held: {r['held']}" if r.get("held") else "") + ("; more next run" if r.get("more") else ""))
    say("last call: " + lastcall_line(r.get("nr")))
    if a.push and (wrote or r["got"]):
        ok, why = push(a.store)
        say(f"store branch {BRANCH}: {'pushed ' + why if ok else why}")
    return 0 if r["got"] or not r.get("ask_failed") else 1


if __name__ == "__main__":
    sys.exit(main())
