/* The trade coach, part 1: the numbers. No drawing, no page: a classic script (window.CoachLogic) that also runs in node.
   It takes a FrontModel.Day (with the shared planner inside) and tells the story of one recorded rule trade, second by second:
   dollars now, distance to the stop and the goal, best and worst moment, what changed since the entry, the grade and two "what if" paths.
   Times are the model's T (New York wall time as seconds). One micro contract, $2 a point, $1.90 costs. Nothing here places an order. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.CoachLogic = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const PV = 2, COMM = 1.9, TICK = 0.25, EVEN = 1.25;                       // EVEN = where our bots put an "even" stop: 1.25 points past the entry, so the costs are paid
  const r4 = (x) => Math.round(x * 4) / 4, clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  const n0 = (x) => Math.round(Math.abs(x)).toLocaleString('en-US'), px = (x) => x.toLocaleString('en-US', { minimumFractionDigits: x % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const px2 = (x) => x.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const usd = (v) => { const r = Math.round(Math.abs(v)); return (r === 0 ? '' : v < 0 ? '\u2212' : '+') + '$' + r.toLocaleString('en-US'); };   // whole dollars with a sign
  const usdPlain = (v) => '$' + n0(v);
  const cents = (v) => (Math.abs(v) < 1 ? Math.round(Math.abs(v) * 100) + ' cents' : '$' + Math.abs(v).toFixed(2));
  const hm = (t, ap) => { const m = Math.floor(t / 60) % 1440, h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (ap === false ? '' : h < 12 ? ' AM' : ' PM'); };
  const dur = (s) => { const m = Math.floor(s / 60); return m < 1 ? 'under 1 min' : m < 60 ? m + ' min' : Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + (m % 60) + ' min' : ''); };
  const durLong = (s) => { const m = Math.max(1, Math.floor(s / 60)), h = Math.floor(m / 60), r = m % 60, a = h ? h + (h === 1 ? ' hour' : ' hours') : '', b = r ? r + (r === 1 ? ' minute' : ' minutes') : ''; return a && b ? a + ' and ' + b : a || b; };
  const pts = (x) => { const v = Math.round(Math.abs(x) * 4) / 4; return v.toLocaleString('en-US', { maximumFractionDigits: 2 }) + (v === 1 ? ' point' : ' points'); };
  const nice = (name) => (/^its /.test(name) || (/'s /.test(name) && !/^(first|the)/i.test(name)) ? name : 'the ' + name.replace(/^The /i, '').replace(/^(Overnight|First|Evening)/, (y) => y.toLowerCase()));
  const NAME = { ema: 'London pullback', macd: 'Fading push', sr: 'New York turn-back' };
  const WHAT = { ema: 'price comes back to its 4-hour average, takes out a recent high or low, and turns again', macd: 'price pokes through a level, the push fades, and it turns back', sr: 'price dips through a level of the day and closes back' };
  /** how often a kind of trade wins, in words he can picture: 79 of 394 is "1 in 5", 146 of 380 is "4 in 10" */
  const odds = (c) => (c.won / c.n < .3 ? `1 in ${Math.round(c.n / c.won)}` : `${Math.round(c.won / c.n * 10)} in 10`), each = (c) => (Math.abs(c.avg) < 1 ? 'about $0' : 'about ' + usd(c.avg));
  const HOURS = { sr: [[570, 720, '9:30 AM to noon']], ema: [[180, 570, '3 to 9:30 AM']], macd: [[120, 300, '2 to 5 AM'], [570, 660, '9:30 to 11 AM']] };
  const DOW = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const dayName = (d) => { const x = new Date(d + 'T12:00:00Z'); return DOW[x.getUTCDay()] + ', ' + MON[x.getUTCMonth()] + ' ' + x.getUTCDate(); };
  const dayShort = (d) => MON[+d.slice(5, 7) - 1] + ' ' + +d.slice(8);

  /** the minute's drawn path up to second T (the model's own walk: open, near end, far end, close) */
  function part(m, T, step) {
    const f = clamp((T - m.t) / step, 0, 1); if (f >= 1) return { h: m.h, l: m.l, c: m.c, full: true };
    const up = m.c >= m.o, P = [m.o, up ? m.l : m.h, up ? m.h : m.l, m.c], k = f * 3, j = Math.min(2, Math.floor(k)), g = k - j, c = P[j] + (P[j + 1] - P[j]) * g * g * (3 - 2 * g);
    let h = Math.max(m.o, c), l = Math.min(m.o, c); for (let q = 1; q <= j; q++) { h = Math.max(h, P[q]); l = Math.min(l, P[q]); } return { h, l, c, full: false };
  }

  class Trade {
    /** day = FrontModel.Day, p = one plan of day.plans(day.t1) that was traded, data = COACH_DATA */
    constructor(day, p, data) {
      Object.assign(this, { day, id: p.id, kind: p.kind, side: p.side, dr: p.dr, name: NAME[p.kind], level: p.level, levelPx: p.px, uid: p.uid, tOn: p.on, tEnd: p.end, entry: p.entry, goal: p.target, x: p.x, code: p.code, });
      const raw = day.P.doc.days[day.day].mock.find((m) => m.id === p.id), on = raw.steps.find((z) => z.c === 'on'), sig = raw.steps.find((z) => z.c === 'signal'), be = raw.steps.find((z) => z.c === 'be');
      this.raw = raw; this.stop0 = on.st; this.want = sig.e; this.tSig = sig.t - day.off; this.be = be ? { t: be.t - day.off, stop: be.st } : null;
      this.risk = (this.entry - this.stop0) * this.dr; this.reach = (this.goal - this.entry) * this.dr;         // points
      this.riskUsd = Math.round((this.risk + TICK) * PV + COMM); this.goalUsd = this.money(this.reach); this.stopUsd = this.money(-(this.risk + TICK));
      const M = day.mins; this.i0 = M.findIndex((m) => m.t >= this.tOn); this.path = [];
      for (let i = this.i0; i < M.length && M[i].t < this.tEnd; i++) this.path.push(M[i]);
      this.key = day.day + '|' + p.id; const X = data || {}, lv = X.level && X.level[this.key]; this.rec = (X.record && X.record[this.key]) || null; this.base = (X.all && X.all[this.key]) || null;
      if (lv) { this.level = lv.name; this.levelPx = lv.px; this.sweep = { t: day.d0 + lv.taken * 60, ext: lv.ext, extAt: day.d0 + lv.extAt * 60 }; }                 // the level the signal really came from
      this.paused = !!(X.paused && X.paused.includes(this.key)); this.lift = X.lifted && X.lifted.includes(day.day) ? X.lift : 0;                            // paused = no account took it; lift = points added to old prices
      this.normal = (data && data.normal && data.normal[day.day] && data.normal[day.day][Math.round((this.tOn - day.t0) / 300)]) || null; this.data = data || null;
      this.normals = (data && data.normal && data.normal[day.day]) || null;
      this._walk(); this.events = this._events(); this.beats = this._beats();
    }
    money(points) { return points * PV - COMM; }
    fav(price) { return (price - this.entry) * this.dr; }
    stopAt(t) { return this.be && t >= this.be.t ? this.be.stop : this.stop0; }
    /** the record of this setup as it stood at T: without this trade until it is over, then with it */
    record(T) { return this.rec && (T == null || T >= this.tEnd ? this.rec.with : this.rec.before); }
    honest(T, long, short) { const c = this.record(T); if (!c) return ''; if (short) return `Wins ${odds(c)} since 2021, ${each(c).replace('about ', '')} a trade.`; if (long) return `Since 2021 this setup won ${c.won} of ${c.n}${c.even ? `, and ${c.even} more got out at the even stop` : ''}. It made ${each(c)} a trade for one micro at our real fills.`; return this.paused ? `Since 2021: wins ${odds(c)}, ${each(c).replace('about ', '')} a trade. This one was paper.` : `Since 2021: wins ${odds(c)}, ${each(c)} a trade.`; }
    /** where a stop order at `st` really fills in our record: one tick past it */
    fill(st) { return st - this.dr * TICK; }

    /** minute by minute: running best and worst, and the minute the goal or the stop was reached */
    _walk() {
      const S = []; let best = { pts: this.fav(this.path[0].o), t: this.tOn }, worst = { ...best }; this.touch = null;
      for (const m of this.path) {
        const hi = this.dr > 0 ? m.h : m.l, lo = this.dr > 0 ? m.l : m.h, st = this.stopAt(m.t); let f = this.fav(hi), a = this.fav(lo);
        if ((lo - st) * this.dr <= 0) { this.touch = { t: m.t, how: 'stop', x: this.fill(st) }; a = this.fav(this.touch.x); f = Math.max(this.fav(m.o), -1e9); }
        else if (f >= this.reach) { this.touch = { t: m.t, how: 'goal', x: this.goal }; f = this.reach; }
        if (f > best.pts) best = { pts: f, t: m.t }; if (a < worst.pts) worst = { pts: a, t: m.t };
        S.push({ best, worst }); if (this.touch) break;
      }
      this.run = S; this.exitUsd = this.money(this.fav(this.x)); this.path = this.path.slice(0, S.length);
      this.tOut = this.touch ? this._sec(this.path.length - 1, (hi, lo) => (this.touch.how === 'goal' ? this.fav(hi) >= this.reach : (lo - this.stopAt(this.touch.t)) * this.dr <= 0)) : this.tEnd;
    }

    /** the first second of minute k at which the drawn path passes a test (its end if it never does) */
    _sec(k, test) { const m = this.path[k], n = this.day.step; for (let q = 0; q < n; q++) { const z = part(m, m.t + q, n); if (this.dr > 0 ? test(z.h, z.l) : test(z.l, z.h)) return m.t + q; } return m.t + n; }

    /** everything the page shows at second T. Only what was known then. */
    at(T) {
      const o = { T, phase: T < this.tOn ? 'before' : T >= this.tEnd ? 'done' : 'on', stop: this.stopAt(T), entry: this.entry, goal: this.goal };
      o.px = r4(this.day.at(T).last); if (o.phase === 'before') return o;
      const k = Math.min(this.path.length - 1, Math.floor((T - this.tOn) / this.day.step)), m = this.path[k], q = part(m, T, this.day.step), prev = k ? this.run[k - 1] : { best: { pts: this.fav(this.path[0].o), t: this.tOn }, worst: { pts: this.fav(this.path[0].o), t: this.tOn } };
      let best = prev.best, worst = prev.worst, out = null; const hi = this.dr > 0 ? q.h : q.l, lo = this.dr > 0 ? q.l : q.h, last = k === this.path.length - 1 && this.touch;
      if (last && (T >= m.t + this.day.step || (this.touch.how === 'goal' ? this.fav(hi) >= this.reach : (lo - this.stopAt(m.t)) * this.dr <= 0))) out = this.touch;
      if (out) { best = this.run[k].best; worst = this.run[k].worst; } else { const f = r4(this.fav(hi)), a = r4(this.fav(lo)); if (f > best.pts) best = { pts: f, t: m.t }; if (a < worst.pts) worst = { pts: a, t: m.t }; }
      if (out && o.phase === 'on') o.phase = 'touched'; o.out = out; const now = out ? out.x : o.px;
      o.price = now; o.pts = r4(this.fav(now)); o.usd = this.money(o.pts); o.best = { ...best, usd: this.money(best.pts), px: this.entry + this.dr * best.pts }; o.worst = { ...worst, usd: this.money(worst.pts), px: this.entry + this.dr * worst.pts };
      o.since = (out ? out.t : T) - this.tOn;                                                                          // the clock of the trade stops at the exit
      const gap = (now - o.stop) * this.dr; o.toStop = { pts: Math.max(0, gap), usd: Math.max(0, gap) * PV }; o.toGoal = { pts: Math.max(0, this.reach - o.pts), usd: Math.max(0, this.reach - o.pts) * PV };
      o.stopUsd = this.money(this.fav(this.fill(o.stop))); o.goalUsd = this.goalUsd; o.even = !!(this.be && T >= this.be.t);
      o.frac = o.pts >= 0 ? Math.min(1, o.pts / this.reach) : Math.max(-1, o.pts / this.risk);                    // the dial: -1 = the first stop, 0 = the entry, +1 = the goal
      o.log = this.events.filter((e) => e.t <= T); return o;
    }

    /** what changed since the entry, each with the second it was known. text = the full sentence, short = the phone's log, so = what the plan says now */
    _events() {
      const E = [], D = this.day, dr = this.dr, P = this.path, add = (t, kind, good, text, short, so, extra) => E.push({ t, at: extra && extra.at != null ? extra.at : t, kind, good, text, short: short || text, so: so || '', ...(extra || {}) }), end = this.touch ? this.touch.t : this.tEnd;
      const buy = dr > 0, side = buy ? 'Bought' : 'Sold', min = this.day.step, way = (g) => (g > 0 ? 'its way' : 'against it'), over = buy ? 'above' : 'under', back = buy ? 'under' : 'above';
      add(this.tOn, 'in', 0, `${side} at ${px2(this.entry)}.`, `${side} at ${px(this.entry)}`, `It risks ${usdPlain(this.riskUsd)} to make ${usdPlain(this.goalUsd)}.`);
      // as many points ahead as the stop was away (in dollars a little less: the costs)
      const k = P.findIndex((m) => this.fav(buy ? m.h : m.l) >= this.risk); this.step = k < 0 ? null : P[k]; this.tStep = k < 0 ? null : this._sec(k, (hi) => this.fav(hi) >= this.risk);
      if (this.step) add(this.tStep, 'step', 1, `It got as far ahead as its stop was away: ${usd(this.money(this.risk))}.`, `Ahead by its risk, ${usd(this.money(this.risk))}`, this.be ? 'Its rule moves the stop at the next candle close.' : 'The plan does not change: it holds for the goal.', { at: this.step.t });
      if (this.be) add(this.be.t, 'even', 1, `Its rule moved the stop to even, ${px(this.be.stop)}.`, 'Stop moved to even', 'From here a stop costs about $0.');
      // the 15-minute check two of the three setups have: out if it never got half its risk ahead and is behind by a third
      if (this.kind !== 'ema' && P.length > 15) add(this.tOn + 900, 'check', 0, `15-minute check passed: it had been ${usdPlain(this.money(this.run[14].best.pts))} ahead.`, '15-minute check passed');
      // crossing the entry price, on minute closes, with a little room so it does not chatter
      const room = this.risk * .1; let pos = 0;
      P.forEach((m) => { const c = this.fav(m.c), s = c > room ? 1 : c < -room ? -1 : 0; if (s && s !== pos) { if (pos !== 0) add(m.t + min, 'cross', s, s > 0 ? `It went ahead again: price was back ${over} the entry.` : `It fell behind: price went back ${back} the entry.`, s > 0 ? 'Ahead again' : 'Fell behind', s > 0 ? '' : 'The plan holds: goal or stop.', { at: m.t }); pos = s; } });
      // gave back most of its best
      let bst = 0, told = 0; P.forEach((m, i) => { const b = this.run[i].best.pts; if (b > bst + this.risk) { bst = b; told = 0; } const c = this.fav(m.c); if (b >= this.risk * 2 && !told && b - c >= b * .75) { told = 1; add(m.t + min, 'gave', -1, `It had given back ${usdPlain((b - c) * PV)} of its best, ${usd(this.money(b))}.`, `Gave back ${usdPlain((b - c) * PV)}`, '', { at: m.t }); } });
      // close to the stop: told when a minute that close has ended, and again only if a later minute ends clearly closer
      let seen = null; P.forEach((m) => { const ev = !!(this.be && m.t >= this.be.t), g = ((buy ? m.l : m.h) - this.stopAt(m.t)) * dr; if (this.be && !ev && m.t >= this.be.t - min) return; if (g <= 0 || g > this.risk * .25 || (ev && m.t < this.be.t + 600) || (seen && seen.ev === ev && g > seen.g * .6)) return; seen = { ev, g }; add(m.t + min, 'near', -1, `${usdPlain(g * PV)} from the ${ev ? 'even stop' : 'stop'}: ${pts(g)}.`, `${usdPlain(g * PV)} from the stop`, ev ? 'ATLAS does nothing: its rule set this price.' : 'ATLAS does nothing: it chose this price before the trade.', { at: m.t, gap: g }); });
      // levels that broke while it was in
      for (const l of D.levels) { if (l.taken == null || l.taken < this.tOn || l.taken >= end || !l.side) continue; const up = l.side === 'above', g = (up ? 1 : -1) * dr; add(l.taken + min, 'level', g, `NQ broke ${up ? 'above' : 'under'} ${nice(l.name)}, ${px(l.px)}: ${way(g)}.`, `Broke ${nice(l.name)}`, '', { at: l.taken, level: l }); }
      // the 15-minute candle closing past the one before it
      const G = D.group(this.tEnd, 15).filter((g) => !g.forming); let tr = 0;
      for (let i = 1; i < G.length; i++) { const g = G[i], q = G[i - 1], t = g.t + 900, s = g.c > q.h ? 1 : g.c < q.l ? -1 : 0; if (!s || s === tr) continue; const was = tr; tr = s; if (t <= this.tOn || t > end || !was) continue; add(t, 'tf', s * dr, `The 15-minute turned ${s > 0 ? 'up' : 'down'}, ${way(s * dr)}.`, `15-minute turned ${s > 0 ? 'up' : 'down'}`); }
      // who pushed: the side that led two 15-minute windows in a row (more than 3% of what traded). "Took over" only for 55% or more, both times.
      let hold = 0, last = 0, lastK = 0; const B = D.bars, most = {}; this.flowSeen = false;
      for (let i = 2; i < B.length; i++) { const b = B[i], t = b.t + 300; if (t > this.tEnd) break; if (t <= this.tOn - 2700) continue; if (b.d == null || B[i - 1].d == null || B[i - 2].d == null) { last = 0; continue; } if (t > this.tOn) this.flowSeen = true;
        const d = b.d + B[i - 1].d + B[i - 2].d, v = b.b + b.s + B[i - 1].b + B[i - 1].s + B[i - 2].b + B[i - 2].s, s = Math.abs(d) > v * .03 ? Math.sign(d) : 0, share = .5 + Math.abs(d) / v / 2, two = s && s === last, strong = share >= .55 && lastK >= .55; last = s; lastK = share; const live = t > this.tOn && !(this.touch && t > this.touch.t + min);
        if (live && share >= .55 && share > (most[s] || 0) + .004 && !(strong && s !== hold)) { most[s] = share; add(t, 'push', s * dr, `${s > 0 ? 'Buyers' : 'Sellers'} pushed hard: ${Math.round(share * 100)}% of 15 minutes was ${s > 0 ? 'bought' : 'sold'}.`, `${s > 0 ? 'Buyers' : 'Sellers'} pushed, ${Math.round(share * 100)}%`, '', { share, net: d }); }
        if (!two || s === hold) continue; hold = s; if (!live) continue; if (strong) most[s] = share;
        const pc = Math.round(share * 100) + '%', w = s > 0 ? ['Buyers', 'Buying', 'bought'] : ['Sellers', 'Selling', 'sold']; add(t, 'flow', s * dr, strong ? `${w[0]} took over: ${pc} of 15 minutes was ${w[2]}.` : `${w[1]} led a little: ${pc} of 15 minutes was ${w[2]}.`, strong ? `${w[0]} took over, ${pc}` : `${w[1]} led, ${pc}`, '', { share, net: d }); }
      // every candle that was really big for its hour, if it was the biggest so far in its direction
      if (this.normals) { const top = {}; for (const b of B) { const t = b.t + 300, med = this.normals[Math.round((b.t - D.t0) / 300)], r = b.h - b.l, q = Math.sign(b.c - b.o); if (b.t < this.tOn || t > end || !med || !q || r < med * 2.5 || r / med <= (top[q] || 0)) continue; top[q] = r / med;
        add(t, 'big', q * dr, `Big candle ${way(q * dr)}: ${q > 0 ? 'up' : 'down'} ${pts(r)}, ${top[q].toFixed(1)}x normal.`, `Big candle ${q > 0 ? 'up' : 'down'}, ${top[q].toFixed(1)}x`, '', { at: b.t, size: top[q] }); } }
      for (const w of D.news || []) if (w[0] >= this.tOn && w[0] < end) add(w[0], 'news', 0, `News: ${w[1]}.`, w[1]);
      if (this.touch) add(this.tOut, this.touch.how, this.touch.how === 'goal' ? 1 : -1, this.touch.how === 'goal' ? `NQ reached the goal, ${px(this.goal)}: ${usd(this.goalUsd)}.` : `NQ hit the stop. Out at ${px2(this.touch.x)}: ${usd(this.exitUsd)}.`, this.touch.how === 'goal' ? `Reached the goal, ${usd(this.goalUsd)}` : `Hit the stop, ${usd(this.exitUsd)}`, '', { at: this.touch.t });
      const rank = { in: 0, step: 1, even: 2, check: 2.5, level: 3, flow: 4, tf: 5, big: 6 }; E.sort((a, b) => a.t - b.t || (rank[a.kind] || 9) - (rank[b.kind] || 9)); return E;
    }

    /** the five or six moments that decide the trade: what the page says there, and how many seconds it stays (15 letters a second, at least 2.5) */
    _beats() {
      const B = [], say = (t, id, text, min) => { if (t < this.tOut || id === 'out') B.push({ t, id, text, hold: Math.max(min || 2.5, text.length / 15) }); }, dr = this.dr, P = this.path, R = this.run, last = R.length - 1, goal = this.touch && this.touch.how === 'goal', clock = this.touch ? dur(this.touch.t - this.tOn) : '';
      say(this.tOn, 'in', `${dr > 0 ? 'Bought' : 'Sold'} at ${px2(this.entry)}. It risks ${usdPlain(this.riskUsd)} to make ${usdPlain(this.goalUsd)}.`);
      if (this.be) say(this.be.t, 'even', `${hm(this.be.t)}. Its rule moved the stop to even: from here a stop costs about $0.`); else if (this.step) say(this.tStep, 'step', `${hm(this.step.t)}. It got as far ahead as its stop was away: ${usd(this.money(this.risk))}.`);
      // the top before the biggest give-back, and (if most of it went) the bottom of that give-back
      let j = 0, g = 0; P.forEach((m, i) => { const d = R[i].best.pts - this.fav(m.c); if (d > g) { g = d; j = i; } }); const top = R[j].best, ti = P.findIndex((m) => m.t === top.t), low = this.events.filter((e) => e.kind === 'near'), gave = this.be && g >= top.pts * .75;
      if (top.pts >= this.risk * .4 && g >= this.risk * .4 && ti >= 0) say(this._sec(ti, (hi) => this.fav(hi) >= top.pts), 'best', `${hm(top.t)}. Its best so far: ${usd(this.money(top.pts))}. The goal was still ${usdPlain((this.reach - top.pts) * PV)} away.`);
      if (gave) say(P[j].t + this.day.step, 'gave', `It gave back ${usdPlain(g * PV)} of its best ${usdPlain(this.money(top.pts))}. The stop is at even, so the worst from here is about $0.`);
      else { const c = this.events.filter((e) => e.kind === 'cross' && e.good < 0 && e.t > top.t).pop(); if (c) say(c.t, 'behind', `${hm(c.at)}. It fell behind. The plan holds until the goal or the stop.`); const n = low[low.length - 1]; if (n) say(n.t, 'near', `${hm(n.at)}. ${usdPlain(n.gap * PV)} from the stop. ATLAS does nothing: it chose this price before the trade.`); }
      if (this.touch) say(this.tOut, 'out', goal ? `Goal reached: ${usd(this.exitUsd)} after ${clock}.` : `Stopped out: ${usd(this.exitUsd)} after ${clock}. That is what it planned to risk.`, 3);
      return B.sort((a, b) => a.t - b.t);
    }
    beat(T) { let b = null; for (const q of this.beats) if (q.t <= T) b = q; return b; }

    /** five rules, one point each. Known only after the exit. */
    grade() {
      if (this._g) return this._g; const R = [], add = (id, tag, name, score, short, text) => R.push({ id, tag, name, score, short, text }), dr = this.dr, S = this.raw.steps, off = this.day.off, L = this.dr > 0, mod = Math.floor(this.tSig / 60) % 1440, win = HOURS[this.kind].find((w) => mod >= w[0] && mod < w[1]);
      const lv = this.sweep ? null : this.day.levels.find((l) => l.px === this.levelPx || (l.also && l.also.some((q) => q.px === this.levelPx))), sweep = this.sweep ? this.sweep.t : this.kind === 'ema' ? S[0].t - off : lv && lv.taken != null ? lv.taken : null, order = sweep != null && sweep < this.tSig && this.tSig <= this.tOn, by = hm(this.tSig), nm = nice(lv ? lv.name : this.level);
      const setup = this.kind === 'ema' ? `NQ climbed through its 4-hour average, took out a recent high and turned down by ${by}` : this.kind === 'sr' ? `NQ ${L ? 'dipped under' : 'poked above'} ${nm} at ${hm(sweep)} and closed back ${L ? 'above' : 'under'} it by ${by}` : `NQ ${L ? 'dipped under' : 'poked above'} ${nm}, ${px2(this.levelPx)}, at ${hm(sweep)} and turned back ${L ? 'up' : 'down'} by ${by}`;
      add('plan', 'Plan', 'Followed the plan', order && win ? 1 : order || win ? .5 : 0, order && win ? 'every step, on time' : 'not every step', `${setup}.${win ? '' : ' That was outside its hours.'}`);
      const worse = (this.entry - this.want) * dr, part = worse / this.risk; add('entry', 'Entry', 'Entry price', part <= .1 ? 1 : part <= .25 ? .5 : 0, worse <= 0 ? 'exactly as planned' : `${cents(worse * PV)} worse`, worse <= 0 ? `The plan said ${px2(this.want)} and it got ${px2(this.entry)}, the same price.` : `The plan said ${px2(this.want)} and it got ${px2(this.entry)}: ${cents(worse * PV)} worse, with ${usdPlain(this.riskUsd)} at risk.`);
      const wider = S.some((z) => z.s === 'on' && (z.st - this.stop0) * dr < 0), slip = this.touch && this.touch.how === 'stop' ? (this.stopAt(this.touch.t) - this.x) * dr : 0;
      add('stop', 'Stop', 'Stop respected', wider || slip > 2 * TICK ? 0 : 1, this.be ? 'only moved closer' : slip ? 'never moved' : 'never moved or hit',
        this.be ? `The stop only moved closer: to even, ${px(this.be.stop)}, at ${hm(this.be.t)}, by its own rule.` : slip ? `The stop stayed at ${px2(this.stop0)}. It got out one tick past it, the slip we always count.` : `The stop stayed at ${px2(this.stop0)} the whole time and price never got there.`);
      const c = this.normal ? this.risk / this.normal : null; add('room', 'Room', 'Gave it room', c == null ? 0 : c >= 1 ? 1 : c >= .5 ? .5 : 0, c == null ? 'not measured' : c >= 1 ? `${c.toFixed(1)} normal candles` : `half a normal candle`,
        c == null ? 'The normal candle at that time is not recorded.' : `The stop was ${c >= 1 ? '' : 'only '}${pts(this.risk)} away. At that hour a normal 5-minute candle is ${pts(Math.round(this.normal))}.`);
      const rule = { target: 'goal', stop: 'stop', be: 'even stop', time: '15-minute check', flat: 'end of the day' }[this.code.split('.')[1]]; add('exit', 'Exit', 'Exit at a rule', rule ? 1 : 0, rule === 'goal' ? 'at its goal' : `at its ${rule}`, `It got out at its ${rule}, a price it picked before the trade began. Nobody guessed.`);
      const score = R.reduce((a, r) => a + r.score, 0), letter = score >= 5 ? 'A' : score >= 4 ? 'B' : score >= 3 ? 'C' : score >= 2 ? 'D' : 'F', lost = this.exitUsd < 0, weak = R.filter((r) => r.score < 1), an = letter === 'A' || letter === 'F' ? 'an ' + letter : 'a ' + letter;
      const c1 = this.rec && this.rec.with, thin = c1 && Math.abs(c1.avg) < 1 ? ' One good win does not make it a good setup.' : '';
      const say = lost ? (weak.length ? `It lost ${usdPlain(this.exitUsd)} and gets ${an}.` : `It lost ${usdPlain(this.exitUsd)} and still gets an A: it kept all five rules and lost what it planned to risk.`)
        : weak.length === 1 && weak[0].id === 'room' ? `It won ${usdPlain(this.exitUsd)} and gets ${an}: its stop was closer than one normal candle, so it needed some luck.` : `It won ${usdPlain(this.exitUsd)} and gets ${an}${thin ? '.' + thin : `: ${weak.length ? 'not every rule was kept' : 'it kept all five rules'}.`}`;
      const about = [{ name: 'About this grade', text: 'Rule trades keep the plan by themselves. The grade mostly shows if the stop had room.' }];
      if (this.paused) about.push({ name: 'This one was paper', text: 'Trading was paused that morning, so no account took it.' });
      if (this.tEnd - this.tOut > 60) about.push({ name: 'When it was booked', text: `NQ was at the ${this.touch.how} at ${hm(this.touch.t)}. The record books it at the candle's close, ${hm(this.tEnd)}.` });
      if (this.lift) about.push({ name: 'About the prices', text: `November prices are lifted ${px(this.lift)} points to join the new contract.` });
      const w = Math.min(...R.map((r) => r.score)); return (this._g = { rules: R, score, letter, say, lost, about, first: R.findIndex((r) => r.score === w) });
    }

    /** the same trade with one thing changed, walked on its own 1-minute bars. ks = the first step as a share of the risk (1 = as far ahead as it risked).
        A stop moved in one minute counts from the next minute; if one minute touches both, the worse one counts. */
    whatIf(ks) {
      ks = ks || 1; const memo = this._w || (this._w = {}); if (memo[ks]) return memo[ks]; const dr = this.dr, step = this.risk * ks, D = this.day, M = D.mins, own = this.be && ks === 1, base = this.exitUsd;
      const go = (even, share) => {                                          // even = share of the risk that moves the stop to even (null = never)
        let cur = this.stop0, moved = null, got = null; for (let i = this.i0; i < M.length; i++) { const m = M[i], hi = this.fav(dr > 0 ? m.h : m.l), lo = dr > 0 ? m.l : m.h; if (Math.floor(m.t / 60) % 1440 >= 955 && Math.floor(m.t / 60) % 1440 < 1080) return { x: M[i - 1].c - dr * TICK, t: m.t, how: 'flat', moved, got };
          if ((lo - cur) * dr <= 0) return { x: this.fill(cur), t: m.t, how: moved ? 'even' : 'stop', moved, got }; if (got == null && hi >= step) got = m.t; if (hi >= this.reach) return { x: this.goal, t: m.t, how: 'goal', moved, got };
          if (even != null && moved == null && hi >= this.risk * even) { moved = m.t; cur = this.entry + dr * EVEN; } } return null; };
      const keep = go(this.be ? 1 : null), a = own ? go(null) : go(ks), u = (z) => this.money(this.fav(z.x)), hit = keep.got, first = this.money(step);
      const half = hit == null ? base : .5 * first + .5 * base, all = this.base, st = all && all.steps[String(ks)];
      const E = { usd: u(a), diff: u(a) - base, t: a.t, how: a.how, moved: a.moved, own }, H = { one: half, two: hit == null ? 2 * base : first + base, twoBase: 2 * base, diff: half - base, first, t: hit };
      const best = this.run[this.run.length - 1].best;
      E.title = own ? 'If it had not moved the stop' : 'Stop moved to even'; H.title = 'Half taken at the first step';
      E.text = hit == null ? `The same ${usd(base)}. Price never got ${pts(step)} ahead, its best was ${pts(best.pts)}.` : own ? `The same ${usd(E.usd)}. Its rule moved the stop at ${hm(this.be.t)}, but price never came back that far.` : Math.abs(E.diff) < .5 ? `The same ${usd(E.usd)}. After the first step price never came back to the entry.` : `${usd(E.usd)} instead of ${usd(base)}: price came back to the entry at ${hm(a.t)}.`;
      H.text = hit == null ? `The same ${usd(base)}. The first step, ${usd(first)}, was never reached.` : `${usd(half)} instead of ${usd(base)} a contract. One out at ${usd(first)}, ${hm(hit)}, one held.`;
      const same = (v) => Math.abs(v - base) < .5, top = this.money(best.pts), other = own ? 'stop left alone' : 'stop to even', m2 = (v) => (Math.abs(v) < .5 ? '$0' : usd(v));
      const proof = all && st ? { n: all.n, keep: all.keep, stop: st.stop, half: st.half, text: `One trade is not proof. The trades like it since 2021 made ${m2(all.keep)} each as they were, ${m2(st.stop)} with the ${other} and ${m2(st.half)} with half taken, at our real fills.`, short: `Trades like it since 2021 made ${m2(all.keep)} each, ${m2(st.stop)} with the ${other}, ${m2(st.half)} with half taken.`, mini: `Trades like it since 2021 made ${m2(all.keep)}, ${m2(st.stop)} and ${m2(st.half)} each.` } : null;
      const line = hit == null ? `It never got ${usdPlain(first)} ahead. Its best was ${usd(top)}, so nothing changes.` : own ? `If it had left its stop alone: ${same(E.usd) ? 'the same ' + usd(base) : `${usd(E.usd)} instead of ${usd(base)}`}. One trade is not proof.` : `If the stop had moved to even at ${usd(first)}: ${same(E.usd) ? 'the same ' + usd(base) : `${usd(E.usd)} instead of ${usd(base)}`}. One trade is not proof.`;
      return memo[ks] = { ks, step, stepPx: this.entry + dr * step, stepUsd: first, hit, even: E, half: H, proof, line, reached: hit != null, base, keep: u(keep) };
    }
  }

  /** the biggest first step this trade really reached (the what if opens there) */
  Trade.prototype.farthest = function (list) { const b = this.run[this.run.length - 1].best.pts; let k = list[0]; for (const q of list) if (b >= this.risk * q) k = q; return k; };

  /** the traded plans of one recorded day, in time order */
  function trades(day, data) { if (!day._coach) day._coach = day.plans(day.t1).filter((p) => p.on != null).sort((a, b) => a.on - b.on).map((p) => new Trade(day, p, data)); return day._coach; }
  /** did a plan really begin? A level nobody reached is not a setup ATLAS passed on */
  const began = (m) => m.steps.some((z) => (m.kind === 'macd' ? true : m.kind === 'ema' ? z.s === 'close' || z.c === 'no.sweep' : /^(sr\.swept|deep|signal|no\.(turn|body|idm|wide|thin|goal))$/.test(z.c)));
  /** why it passed: a full sentence that is true for this one, and short words for the chart */
  function reason(day, p, m, F) {
    const hi = p.dr > 0 ? 'low' : 'high', lv = nice(p.level), deep = p.dr > 0 ? 'dip' : 'push', w = p.when.replace(/^No trade: /, ''); F = F || {};
    switch (p.code) {
      case 'no.sweep': return F.past ? [`It went too far past the last ${hi}s: ${Math.round(F.past)} points, and the rule allows about ${Math.round(F.room)}.`, `went too far past the ${hi}s`, 'went too far'] : [`It turned back without taking out a recent ${hi}.`, `no recent ${hi} taken`, `no recent ${hi}`];
      case 'no.idm': return F.under ? [`The nearest smaller ${hi} was ${Math.round(F.under)} points ${p.dr > 0 ? 'above' : 'under'} it. The rule wants one within ${Math.round(F.room)}.`, `no smaller ${hi} close by`, `no smaller ${hi}`] : [`No smaller ${hi} was taken out first.`, `no smaller ${hi} first`, `no smaller ${hi}`];
      case 'no.div': return [`It turned back, but the push was not fading.`, 'push not fading', 'push not fading'];
      case 'no.turn': return [`NQ went through ${lv} and did not turn back in time.`, 'did not turn back', 'no turn back'];
      case 'no.body': return [`It turned back, but that candle was too weak.`, 'candle too weak', 'candle too weak'];
      case 'no.trend': return ['The trend no longer pointed one way.', 'trend not clear', 'trend not clear'];
      case 'no.wide': return [w.replace(/^the (dip|poke|push|pop|rise)/, 'The $1').replace('1 contract', 'One contract'), 'too much at risk', 'risk too big'];
      case 'no.hours': return began(m) ? ['The hours of this setup ended first.', 'hours ended', 'hours ended'] : [`NQ never got to ${lv}.`, 'never reached', 'never reached'];
      default: return [w.charAt(0).toUpperCase() + w.slice(1), 'missed a step', 'missed a step'];
    }
  }
  /** what ATLAS looked at and passed on, as known at T. .began = a real setup, not only a level it watched */
  function passed(day, T, data) { const X = (data && data.facts) || {}, M = day.P.doc.days[day.day].mock; return day.plans(T).filter((p) => p.state === 'cancelled').map((p) => { const m = M.find((q) => q.id === p.id), [why, short, mini] = reason(day, p, m, X[day.day + '|' + p.id]); return { id: p.id, kind: p.kind, name: NAME[p.kind], side: p.side, level: p.level, px: p.px, t: p.end, why, short, mini, code: p.code, began: began(m) }; }).sort((a, b) => a.t - b.t); }
  /** the plan ATLAS watches, with the level it really watches at T */
  function level(day, p, T, data) { const v = data && data.level && data.level[day.day + '|' + p.id]; return v && T >= day.d0 + v.from * 60 ? { name: v.name, px: v.px } : { name: p.level, px: p.px }; }
  /** the 4-hour average under a London pullback at the last closed candle, and how many recent highs were taken by then */
  function average(day, T, data) { const A = data && data.avg && data.avg[day.day], v = A && A[Math.floor((T - day.d0) / 300) * 5]; return v ? { px: v[0], taken: v[1] } : null; }
  return { Trade, trades, passed, began, level, average, odds, each, part, usd, usdPlain, cents, pts, px, px2, hm, dur, durLong, nice, clamp, dayName, dayShort, NAME, WHAT, PV, COMM, TICK };
});
