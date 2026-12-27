"""The nightly run of the paper desk. SIMULATED MONEY ONLY. Decide -> write it down -> wait -> look -> book. State is recomputed from the ledger each time."""
from __future__ import annotations

import json
import os
import threading
import time

from memelab import costs, loader

from . import book as B
from .ledger import HERE, Broken, Ledger, check, digest
from .sources import CHAIN, Down

ROOT = os.path.dirname(os.path.dirname(HERE))
STATE = os.path.join(ROOT, "research", "memelab", "paper_state.json")
NOTE = "Simulated money. No real trade was made, and nothing here can make one."
BAIT = "The plus is mostly one script's bait: one operator buys his own coins, then empties the pool. Even a paper plus does not show that a stranger could earn it."
OPERATOR = {"id": "operator", "need": 10, "part": 0.5, "words": "Written before the first coin trade was closed. After a coin trade is closed, the buyers of the coin's first hour are read (memelab/odds/crowd.py). "
            "A coin is operator-run when it has 10 or more buyers and at least half of them also bought another coin in this ledger (a wallet in more than half of all coins, and in more than 3, is a shared doorway and does not count). "
            "Both groups are counted apart. The label is worked out again from all coins in the ledger at each run, so an early coin can get it later. It never changes what is bought or sold."}
KEEP = ("kind", "block", "a", "b", "fee", "pool", "quote", "token", "coin_is0", "dec", "born")


def settings():
    with open(os.path.join(HERE, "settings.json"), encoding="utf-8") as f:
        return json.load(f)


def bounded(fn, seconds):
    """fn() on a side thread, given up after `seconds`: one slow source cannot hold the run."""
    box = {}

    def go():
        try:
            box["ok"] = fn()
        except Exception as e:                       # noqa: BLE001 - every failure of a source is the same to us: no look
            box["err"] = e
    th = threading.Thread(target=go, daemon=True)
    th.start()
    th.join(max(0.1, seconds))
    if "ok" in box:
        return box["ok"]
    if "err" in box:
        e = box["err"]
        raise e if isinstance(e, Down) else Down("%s: %s" % (type(e).__name__, str(e)[:80]))
    raise Down("too slow, given up after %d s" % seconds)


class Run:
    def __init__(self, src, folder=None, state=None, cfg=None, budget=270):
        self.s, self.cfg = src, cfg or settings()
        self.dir = folder or os.path.join(HERE, "ledger")
        self.state_path = state or STATE
        self.end = src.now() + budget
        self.f, self.a = self.cfg["fills"], self.cfg["account"]
        self.usd, self.tax = self.a["max_usd_a_coin"], self.f["tax_each_way_shown_too"]
        self.problems, self.meanwhile = [], None

    def left(self):
        return self.end - self.s.now()

    def desks(self, book, kind=None):
        return [d for d in self.cfg["desks"] if d["book"] == book and (kind is None or d["kind"] == kind)]

    def book(self, led, d):
        return B.Book(led.rows, d["id"], self.a)

    def ask(self, what, fn, most=60, keep=8):
        """A source's answer, or None with the problem noted."""
        try:
            return bounded(fn, min(most, self.left() - keep))
        except Down as e:
            self.problems.append("%s: %s" % (what, e))
            return None

    # --- booking
    def sell(self, led, x, look, why, at):
        dead = not look["ok"] or look["price"] == 0 or look["liq"] < self.f["min_pool_usd"]
        back = [0.0, 0.0] if dead else B.sell_pool(x, look, CHAIN, self.tax)
        led.add("sell", at, desk=x["desk"], key=x["key"], coin=x["coin"], t=look["t"], look=look, back=back[0], back_tax=back[1], dead=dead, why="dead: under $%d in the pool" % self.f["min_pool_usd"] if dead else why,
                **({"shadow": True} if x.get("shadow") else {}))

    def no_look(self, led, x, due, why, now):
        """Not a price and not a zero yet: it stays open, until the time limit."""
        if now - due >= 3600 * self.f["unknown_limit_h"]:
            led.add("sell", now, desk=x["desk"], key=x["key"], coin=x["coin"], t=int(now), look=None, back=0.0, back_tax=0.0, dead=False, why="unknown for %d hours, booked at $0" % self.f["unknown_limit_h"],
                    **({"shadow": True} if x.get("shadow") else {}))
        elif x.get("asked", -1) != int(now // self.cfg["slot_s"]):
            led.add("unknown", now, desk=x["desk"], key=x["key"], coin=x["coin"], due=int(due), slot=int(now // self.cfg["slot_s"]), why=str(why)[:100])

    def settle_chain(self, led, book):
        """Sell what was bought an hour or more ago, at the first block a minute after its planned moment. The moment was fixed when it was bought."""
        now, due = self.s.now(), []
        for d in self.desks(book, "chain"):
            due += [(x["t"] + d["hold_s"], x) for x in self.book(led, d).trades.values() if x["back"] is None and x["t"] + d["hold_s"] + self.f["delay_s"] + 30 <= now]
        if not due:
            return
        looks = self.ask("exit looks", lambda: self.s.looks([x["pool"] for _, x in due], [t + self.f["delay_s"] for t, _ in due]))
        for i, (t, x) in enumerate(due):
            k = looks[i] if looks else {"ok": False, "why": self.problems[-1]}
            if k["ok"] and k["t"] >= t + self.f["delay_s"]:
                self.sell(led, x, k, "time: one hour", now)
            else:
                self.no_look(led, x, t, k.get("why") or "no answer", now)

    def halt(self, led, book):
        for d in self.desks(book):
            if d["kind"] in ("chain", "listed"):
                b = self.book(led, d)
                if b.broke() and not b.halted:
                    led.add("halt", self.s.now(), desk=d["id"], t=max(x["sold"] for x in b.closed()), equity=round(b.equity(), 2), why="down %d%%: this desk never buys again" % round(100 * self.a["stop_loss_share"]))

    # --- the live book
    def decide(self, led, d, items, slot):
        """Write each wish down BEFORE any price for it is looked at. Returns what may be bought."""
        out = []
        for coin, extra in items:
            b, now = self.book(led, d), self.s.now()
            if coin in b.seen and d["kind"] == "chain":
                continue
            key = "%s:%d:%s" % (d["id"], slot, coin)
            why = b.room(self.usd, waiting=len(b.pending))
            if why:
                led.add("miss", now, desk=d["id"], key=key, coin=coin, why=why)
            else:
                out.append(led.add("decide", now, desk=d["id"], key=key, coin=coin, side="buy", usd=self.usd, **extra))
        return out

    def listed_wishes(self, led, slot):
        """(buys, sells) of the two listed desks, from closed daily bars only."""
        buys, sells, ds = {}, [], self.desks("live", "listed")
        day = int(self.s.now() // 86400)
        done = {(r["desk"], r["day"]) for r in led.rows if r["ev"] == "signal"}
        if not ds or all((d["id"], day) in done for d in ds):
            return buys, sells
        bars = {}
        for c in self.cfg["listed_coins"]:
            if self.left() < 120:
                break
            r = self.ask(c + " bars", lambda c=c: self.s.bars(c) or [], 25)
            if r is not None:                        # None = could not ask, [] = the exchange has no such pair any more
                bars[c] = r
        fresh = {c: r for c, r in bars.items() if r and r[-1][0] >= (day - 1) * 86400}
        if len(fresh) < len(self.cfg["listed_coins"]) / 2:
            self.problems.append("listed desks: bars of only %d coins, no signal today" % len(fresh))
            return buys, sells
        week = time.strftime("%G-%V", time.gmtime(self.s.now()))
        for d in ds:
            if (d["id"], day) in done:
                continue
            b, want, extra = self.book(led, d), [], {}
            held = {x["coin"]: x for x in b.open()}
            off = [c for c in held if c in bars and (not bars[c] or bars[c][-1][0] < (day - 4) * 86400)]
            sells += [(held[c], "it stopped trading") for c in off]
            if "trail" in d:
                for c, x in held.items():
                    since = [r[4] for r in bars.get(c, []) if r[0] + 86400 > x["t"]]
                    if c not in off and since and since[-1] <= (1 - d["trail"]) * max(since):
                        sells.append((x, "closed %d%% under its best close" % round(100 * d["trail"])))
                want = [c for c, r in fresh.items() if len(r) > d["high"] and c not in held and r[-1][4] > max(q[2] for q in r[-1 - d["high"]:-1])]
            else:
                weeks = {r["week"] for r in led.rows if r["ev"] == "signal"} | {time.strftime("%G-%V", time.gmtime(led.rows[0]["at"]))}
                if week not in weeks:
                    up = sorted(((r[-1][4] / r[-1 - d["look"]][4] - 1, c) for c, r in fresh.items() if len(r) > d["look"]), reverse=True)
                    top = [c for u, c in up[:d["top"]] if u > 0]
                    want = [c for c in top if c not in held]
                    sells += [(x, "no longer in the top %d" % d["top"]) for c, x in held.items() if c not in top and c not in off]
                    extra = {"ranked": True}
            buys[d["id"]] = want
            led.add("signal", self.s.now(), desk=d["id"], day=day, week=week if extra else "", coins=len(fresh), want=want)
        return buys, sells

    def wait_after(self, t):
        """The minute between the decision and the look is used to read the chain book, on a short leash."""
        due = t + self.f["delay_s"] + 1
        led, end = self.meanwhile, self.end
        if led and led.rows and due - self.s.now() > 30:
            self.meanwhile, self.end = None, min(end, due + 15)
            try:
                self.chain(led, 15, 1)
            except Exception as e:                   # noqa: BLE001 - the looks that are due come first
                self.problems.append("chain book: %s %s" % (type(e).__name__, str(e)[:80]))
            finally:
                self.end = end
        if due > self.s.now():
            self.s.sleep(due - self.s.now())

    def quote_after(self, sym, t):
        q = self.ask(sym + " price", lambda: self.s.quote(sym), 25)
        return q if q and q["t"] >= t + self.f["delay_s"] else None

    def live(self, led):
        now, by = self.s.now(), {d["id"]: d for d in self.desks("live")}
        slot = int(now // self.cfg["slot_s"])
        for d in by.values():                        # a run that was cut off between the decision and the look: never filled later from memory
            for r in list(self.book(led, d).pending.values()):
                led.add("miss", now, desk=d["id"], key=r["key"], coin=r["coin"], why="the run stopped before the look")
        self.settle_chain(led, "live")
        self.halt(led, "live")
        if self.changed(led) or any(r["ev"] == "slot" and r["slot"] == slot for r in led.rows):
            return
        led.add("slot", now, slot=slot)
        buys, sells = self.listed_wishes(led, slot)
        got = {}
        for d in self.desks("live", "chain"):
            if self.book(led, d).halted:
                continue
            if "born_within_s" in d:
                r = self.ask("new coins", lambda d=d: self.s.births(self.s.now() - d["born_within_s"]), 40)
                got[d["id"]] = r[0] if r else []
            else:
                got[d["id"]] = self.ask("random coins", lambda d=d: self.s.drawn(led.head, d["a_run"], d["born_days_ago"]), 45) or []
        chain, listed = [], []
        for i, cs in got.items():
            chain += self.decide(led, by[i], [(CHAIN + ":" + c["pool"], {"pool": {k: c.get(k) for k in KEEP}}) for c in cs], slot)
        for i, cs in buys.items():
            listed += self.decide(led, by[i], [(c, {}) for c in cs], slot)
        hold = next((d for d in by.values() if d["kind"] == "bitcoin"), None)
        first = hold and not self.book(led, hold).trades
        if first:
            listed.append(led.add("decide", self.s.now(), desk=hold["id"], key=hold["id"] + ":%d:BTC" % slot, coin="BTC", side="buy", usd=self.a["start_usd"]))
        out = [(x, led.add("wish_sell", self.s.now(), desk=x["desk"], key=x["key"], coin=x["coin"], why=w)) for x, w in sells]
        if not (chain or listed or out):
            return
        self.wait_after(led.rows[-1]["at"])
        if chain:
            looks = None
            for _ in range(3):                       # the newest block can be a few seconds older than our clock
                looks = self.ask("entry looks", lambda: self.s.looks([r["pool"] for r in chain]), 40)
                if looks is None or looks[0]["t"] >= chain[-1]["at"] + self.f["delay_s"]:
                    break
                self.s.sleep(13)
            for i, r in enumerate(chain):
                self.fill(led, r, looks[i] if looks else None, r["at"])
        for r in listed:
            q = self.quote_after(r["coin"], r["at"])
            if not q or q["gone"]:
                led.add("miss", self.s.now(), desk=r["desk"], key=r["key"], coin=r["coin"], why="no price" if not q else "not traded any more")
                continue
            led.add("buy", self.s.now(), desk=r["desk"], key=r["key"], coin=r["coin"], usd=r["usd"], t=q["t"], decided=r["at"], delay_s=q["t"] - r["at"], look=q, **B.buy_listed(r["usd"], q["ask"]))
        for x, w in out:
            q = self.quote_after(x["coin"], w["at"])
            if not q:
                self.no_look(led, x, x.get("due", w["at"]), "no price", self.s.now())
                continue
            back = [0.0, 0.0] if q["gone"] else B.sell_listed(x, q["bid"])
            led.add("sell", self.s.now(), desk=x["desk"], key=x["key"], coin=x["coin"], t=q["t"], decided=w["at"], look=q, back=back[0], back_tax=back[1], dead=q["gone"], why="dead: not traded any more" if q["gone"] else w["why"])

    def fill(self, led, r, look, decided, **kw):
        """A buy from a look strictly after the decision, or a logged miss."""
        now, base = self.s.now(), dict(desk=r["desk"], key=r["key"], coin=r["coin"], **kw)
        if look is None or not look["ok"]:
            led.add("miss", now, why="no look: %s" % ((look or {}).get("why") or "source down"), **base)
        elif look["t"] < decided + self.f["delay_s"]:
            led.add("miss", now, why="the look was not %d s after the decision" % self.f["delay_s"], **base)
        elif not look["price"] or look["liq"] < self.f["min_pool_usd"]:
            led.add("miss", now, why="cannot be bought: under $%d in the pool" % self.f["min_pool_usd"], look=look, **base)
        else:
            got = B.buy_pool(r["usd"], look, CHAIN, self.tax)
            if got is None:
                led.add("miss", now, why="cannot be bought", look=look, **base)
            else:
                led.add("buy", now, usd=r["usd"], t=look["t"], decided=int(decided), delay_s=int(look["t"] - decided), look=look, pool=r["pool"], **base, **got)

    # --- the chain book: the rule first, the coins born after it later
    def chain(self, led, keep=55, most=99):
        self.settle_chain(led, "chain")
        self.halt(led, "chain")
        for d in self.desks("chain") if not self.changed(led) else []:
            wait, slack = d["decide_after_birth_s"] + self.f["delay_s"], 120
            while self.left() > keep and most > 0:
                most -= 1
                upto = next((r["upto"] for r in reversed(led.rows) if r["ev"] == "read" and r["desk"] == d["id"]), led.rows[0]["at"])
                last = min(upto + 14400, int(self.s.now() - wait - d["hold_s"] - self.f["delay_s"] - 60 - slack))
                if last - upto < 600:
                    break
                r = self.ask("coins born since the last run", lambda: self.s.births(upto, last), 75, 5)
                if r is None:
                    break
                known = {x["coin"] for x in led.rows if x["ev"] in ("buy", "miss") and x["desk"] == d["id"]}
                tokens = {x["pool"]["token"] for x in led.rows if x["ev"] == "buy" and x["desk"] == d["id"]}
                cs = [c for c in r[0] if CHAIN + ":" + c["pool"] not in known and c["token"] not in tokens]
                a = self.ask("their pools at the buy", lambda: self.s.looks(cs, [int(c["born"]) + wait for c in cs]), 60, 4) if cs else []
                if a is None:
                    break
                back = [(i, k["t"] + d["hold_s"] + self.f["delay_s"]) for i, k in enumerate(a) if k["ok"] and k["price"] and k["liq"] >= self.f["min_pool_usd"]]
                z = self.ask("their pools an hour later", lambda: self.s.looks([cs[i] for i, _ in back], [t for _, t in back]), 60, 2) if back else []
                if z is None:
                    break
                later = {i: k for (i, _), k in zip(back, z)}
                for i, c in enumerate(cs):               # in the order they were born, so the limits bite as they would have
                    b, t, coin = self.book(led, d), a[i]["t"], CHAIN + ":" + c["pool"]
                    why = b.room(self.usd, t)
                    row = dict(desk=d["id"], key="%s:%s" % (d["id"], coin), coin=coin, usd=self.usd, pool={k: c.get(k) for k in KEEP})
                    if why and not why.startswith("stopped"):
                        led.add("miss", self.s.now(), desk=d["id"], key=row["key"], coin=coin, why=why)
                        continue
                    self.fill(led, row, a[i], int(c["born"]) + d["decide_after_birth_s"], **({"shadow": True} if why else {}))
                    if led.rows[-1]["ev"] == "buy":
                        x, k = self.book(led, d).trades[row["key"]], later[i]
                        if k["ok"]:
                            self.sell(led, x, k, "time: one hour", self.s.now())
                        else:
                            self.no_look(led, x, x["t"] + d["hold_s"], k["why"], self.s.now())
                        self.halt(led, "chain")
                led.add("read", self.s.now(), desk=d["id"], since=upto, upto=last, coins=len(cs))

    # --- operator-run or not: only a label on closed trades, never a reason to buy
    def label(self, led, book):
        have = {r["coin"] for r in led.rows if r["ev"] == "crowd"}
        for d in self.desks(book, "chain"):
            for x in self.book(led, d).closed(True):
                if x["coin"] in have or self.left() < 25:
                    continue
                r = self.ask("buyers", lambda x=x: self.s.buyers(x["pool"]), 20, 5)
                if r is None:
                    return
                have.add(x["coin"])
                led.add("crowd", self.s.now(), coin=x["coin"], buys=r["buys"], wallets=sorted(r["wallets"]))

    def groups(self, led, b):
        """The closed trades in two groups, coins after the stop included: that is evidence, not money."""
        books = {r["coin"]: r for r in led.rows if r["ev"] == "crowd"}
        try:
            ran = self.s.same_hands(books, OPERATOR["need"], OPERATOR["part"]) if books else set()
        except Down as e:
            self.problems.append("operator label: %s" % e)
            books, ran = {}, set()
        out = {}
        for k, test in (("operator_run", lambda c: c in ran), ("others", lambda c: c in books and c not in ran), ("not_read_yet", lambda c: c not in books)):
            v = [x["back"] - x["usd"] for x in b.closed(True) if test(x["coin"])]
            out[k] = {"trades": len(v), "net": round(sum(v), 2), "ahead": sum(p > 0 for p in v)}
        return out

    # --- all of it
    def start(self, led, which):
        if not led.rows:
            led.add("start", self.s.now(), book=which, note=NOTE, settings=self.cfg, settings_hash=digest(self.cfg),
                    promise="From this moment on, by these rules only. No trade from before this line may ever be added." if which == "live" else
                    "Every new coin born after this moment is bought and sold by these rules, whatever becomes of it. It is read back later from the chain's record.")

        if not any(r["ev"] == "rule" and r["id"] == OPERATOR["id"] for r in led.rows):
            led.add("rule", self.s.now(), **OPERATOR)

    def changed(self, led):
        if led.rows[0]["settings_hash"] == digest(self.cfg):
            return False
        self.problems.append("settings.json is not the one the ledger started with: nothing is bought, open trades are only closed")
        return True

    def nightly(self):
        os.makedirs(self.dir, exist_ok=True)
        lock = os.path.join(self.dir, "running.lock")
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > 900:
            os.remove(lock)                          # left behind by a run that was cut off
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            return {"skipped": "another run is going", "simulated": True}
        try:
            old = {}
            if os.path.exists(self.state_path):
                with open(self.state_path, encoding="utf-8") as f:
                    old = json.load(f)
            leds, bad = {}, []
            for which in ("live", "chain"):
                p = os.path.join(self.dir, which + ".jsonl")
                o = (old.get("ledger") or {}).get(which) or {}
                ok, words = check(p, o.get("head"), o.get("lines"))
                if ok:
                    leds[which] = Ledger(p)
                else:
                    bad.append(words)
                    self.problems.append("LEDGER: " + words)
            for which, led in leds.items() if not bad else []:       # one broken file = nothing is written anywhere until somebody looked
                self.start(led, which)
            self.meanwhile = leds.get("chain")
            for which, led in leds.items() if not bad else []:
                try:
                    getattr(self, which)(led)
                except Broken:
                    raise
                except Exception as e:               # noqa: BLE001 - a bug in one book must not stop the other or the state file
                    self.problems.append("%s book stopped: %s %s" % (which, type(e).__name__, str(e)[:120]))
            for which, led in leds.items() if not bad else []:
                self.label(led, which)
            if bad:
                old.update(at=int(self.s.now()), simulated=True, ok=False, problems=self.problems)
                state = old
            else:
                state = self.state(leds)
            self.save(state)
            return state
        finally:
            os.remove(lock)

    def save(self, state):
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        tmp = self.state_path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(state, f, indent=1, allow_nan=False)
        os.replace(tmp, self.state_path)

    def mark(self, led):
        """Today's worth of what the listed desks and bitcoin hold: bid, costs out. Once per slot."""
        slot, eq, px = int(self.s.now() // self.cfg["slot_s"]), {}, {}
        if any(r["ev"] == "mark" and r["slot"] == slot for r in led.rows):
            return
        for d in self.desks("live"):
            b = self.book(led, d)
            v = b.cash()
            for x in b.open():
                if d["kind"] in ("listed", "bitcoin"):
                    if x["coin"] not in px:
                        px[x["coin"]] = self.ask(x["coin"] + " worth now", lambda x=x: self.s.quote(x["coin"]), 20, 3)
                    q = px[x["coin"]]
                    v += x["usd"] if q is None else B.sell_listed(x, q["bid"])[0]
                else:
                    v += x["usd"]
            eq[d["id"]] = round(v, 2)
        led.add("mark", self.s.now(), slot=slot, equity=eq)

    def state(self, leds):
        self.mark(leds["live"])
        out, op, cl = [], [], []
        for d in self.cfg["desks"]:
            led = leds[d["book"]]
            b = self.book(led, d)
            line = [[led.rows[0]["at"], float(self.a["start_usd"])]]
            if d["book"] == "live":
                line += [[t, v] for t, v in b.marks]
            else:
                line += [[x["sold"], round(b.equity(x["sold"]), 2)] for x in sorted(b.closed(), key=lambda x: x["sold"])]
            row = {"id": d["id"], "name": d["name"], "why": d["why"], "tag": d.get("tag"), "book": d["book"], **b.numbers(), "cash": round(b.cash(), 2), "equity": line[-1][1], "equity_line": line[-400:]}
            if d["kind"] == "chain":
                row["groups"] = self.groups(led, b)
            if d["id"].startswith("new_hour"):
                row["why"] = BAIT + " " + d["why"]
            if d["book"] == "chain":
                sh = [x for x in b.closed(True) if x.get("shadow")]
                up = next((r["upto"] for r in reversed(led.rows) if r["ev"] == "read"), led.rows[0]["at"])
                row.update(read_up_to=up, hours_behind=round(max(0, self.s.now() - up - d["hold_s"] - 480) / 3600, 1), after_the_stop={"trades": len(sh), "net": round(sum(x["back"] - x["usd"] for x in sh), 2), "note": "coins the rule would have bought after the desk was stopped: counted as evidence, never as money"})
            out.append(row)
            slim = lambda x, d=d: {"desk": d["id"], "coin": x["coin"], "symbol": x["coin"].split(":")[-1][:10], "chain": CHAIN if d["kind"] == "chain" else None, "t": x["sold"] or x["t"], "bought": x["t"], "usd": x["usd"], "price": x["look"].get("price") or x["look"].get("ask"), "pool_usd": x["look"].get("liq"), "delay_s": x["delay_s"], "simulated": True}
            op += [dict(slim(x), state="unknown" if x["unknown"] else "open") for x in b.open()]
            cl += [dict(slim(x), sold=x["sold"], back=round(x["back"], 2), value=round(x["back"], 2), pnl=round(x["back"] - x["usd"], 2), dead=x["dead"], why=x["why"]) for x in b.closed()]
        main = out[0]
        return {"at": int(self.s.now()), "simulated": True, "ok": True, "note": NOTE + " The money at the top is the first desk's; every desk has its own simulated $%d." % self.a["start_usd"], "start": self.a["start_usd"],
                "equity": main["equity"], "cash": main["cash"], "desks": out, "open": op, "closed": sorted(cl, key=lambda x: x["sold"])[-50:],
                "limits": {**self.a, **{k: v for k, v in self.f.items() if k != "note"}, "network_fee_round_trip_usd": round(2 * costs.network(CHAIN), 2)},
                "proof": proof_marks(), "operator_rule": OPERATOR["words"], "ledger": {k: {"lines": len(v.rows), "head": v.head} for k, v in leds.items()}, "problems": self.problems}


def proof_marks():
    p = os.path.join(HERE, "proof.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)["rule"]


assert loader.DEAD_LIQ == settings()["fills"]["min_pool_usd"]
