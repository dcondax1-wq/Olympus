/* What happens next, part 3: the picture and the words. Numbers come from logic.js, light from fan.js, the chart from shared/chart.js.
   When NQ comes to a level, every past first touch of that kind of level opens from it as a fan: one thread = one real next hour. Then today draws its own thread over it.
   Mint = went past the level, slate = came back, for highs and lows alike. Blue and red belong to the candles. */
(function (Mix) {
  'use strict';
  const M = window.FrontModel, L = window.NextLogic, C = window.MixChart, { clamp, mix, f0, hm } = M, esc = Mix.esc, $ = (r, s) => r.querySelector(s), id = (x) => document.getElementById(x);
  const PAST = '#7df5c0', BACK = '#b6c9da', S = { hour: false, fast: false, rnd: false, pick: null, hit: null, bar: null, auto: true };
  let H = null, fan = null, app = null, D = null, days = {}, st = null, q = null, flt = null, cache = new Map(), own = null, goal = null, anc = null, ms0 = 0, B = null, keys = {}, newest = null, stay = null, chip = null, chipDo = null, lastT = null, slowMs = 0, slowK = '', barMs = 0, home = null, boxes = [], mem = new Map(), timer = 0;
  // ---- numbers in words. One micro = $2 a point. Today's own numbers are exact to the tick
  const tick = (x) => Math.round(Math.abs(x) * 4) / 4, pn = (x) => tick(x).toLocaleString('en-US'), pts = (x) => pn(x) + (tick(x) === 1 ? ' point' : ' points'), money = (d) => '$' + (d % 1 ? d.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',') : f0(d)), usd = (x) => money(tick(x) * 2), usd0 = (x) => '$' + f0(Math.round(Math.abs(x)) * 2);
  const the = (e) => (/'s /.test(e.name) && !/^first/.test(e.name) ? e.name : 'the ' + e.name), cap = (s) => s[0].toUpperCase() + s.slice(1), side = (e, y) => (y > 0 === e.up ? 'above' : 'under'), pastBack = (y) => (y > 0 ? 'past' : 'back'), num = (n, one) => (n === 0 ? 'none' : f0(n)) + (one || '');
  const brief = (t) => t.replace(/ [\d,.]+$/, '').replace(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*'s/, '$1').replace(/^Overnight/, 'Night').replace(/^First half hour's/, 'First 30 min').replace(' and ', ', '), longDate = (d) => M.date(d).slice(4) + ', ' + d.slice(0, 4);
  const listOf = (a) => (a.length > 1 ? a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1] : a[0]), joined = (A) => { const w = A[0].up ? ' high' : ' low'; return A.length > 1 ? listOf(A.map((x) => x.name.replace(w, ''))) + w : A[0].name; };

  // ---------------------------------------------------------------- the counts
  /** one level's past first touches, only sessions before the shown day. f = { hour: 0..23 or null, fast } */
  function ask(e, f) {
    const k = [D.day, e.id, f.hour == null ? '' : f.hour, f.fast ? 1 : ''].join('|'); let r = cache.get(k); if (r) return r;
    r = H.query(e.id, { day: D.day, hour: f.hour, fast: !!f.fast }); const K = H.kind(e.id); r.key = k; r.y = K.y; r.ends = r.idx.map((i) => K.y[i * 13 + 12]).sort((a, b) => a - b); r.share = r.n ? r.past / r.n : 0; r.w = [1, 1]; r.date = (i) => H.dates[K.s[i]]; cache.set(k, r); if (cache.size > 300) cache.delete(cache.keys().next().value); return r;
  }
  /** what the fan draws for it: the real cases, or one random price for each of them. Threads, glow and bars split past / back exactly like the counts beside them */
  function drawn(e, r) {
    const N = app.ch.big ? 56 : 44; if (!S.rnd) { if (r.pickN !== N) { r.pickN = N; r.pick = H.sample(r.y, r.idx, r.share, N); } return r; }
    let t = r.tw; if (!t) { const K = H.kind(e.id), idx = H.twins(e.id, r.f), ends = idx.map((i) => K.ry[i * 13 + 12]), p = ends.filter((v) => v > 0).length, n = idx.length, share = r.base.n ? r.base.past / r.base.n : 0; t = r.tw = { y: K.ry, idx, n, share, w: [p ? share * n / p : 0, n - p ? (1 - share) * n / (n - p) : 0], ends: ends.sort((a, b) => a - b), date: (i) => H.dates[K.rday[i]] }; }
    if (t.pickN !== N) { t.pickN = N; t.pick = H.sample(t.y, t.idx, t.share, N); } return t;
  }
  const hourOf = (e, T) => (e.tt != null && e.tt <= T ? e.hour : H.hourOf(clamp(Math.floor((T - D.M.t0) / 300), 0, 275)));

  // ---------------------------------------------------------------- one step
  function update(a, T) {
    app = a; const ch = app.ch, now = performance.now(), dt = ch.still ? 1 : clamp((now - ms0) / 1000, .001, .05); ms0 = now; const jump = lastT == null || Math.abs(T - lastT) > 900; lastT = T; if (jump) { S.auto = true; stay = null; setBar(null); }
    const t = D.touches.filter((e) => e.tt <= T && !e.late).pop(), tk = t ? t.id : ''; if (tk !== newest) { if (newest !== null) { S.pick = S.hit = null; setBar(null); S.auto = true; } newest = tk; }            // the newest touch takes the stage at once
    st = H.now(D, T, S.pick, stay); stay = !S.pick && st.phase === 'near' ? st.e.id : null; if (S.bar && app.playing && now - barMs > 5200) setBar(null);
    const e = st.e, live = st.live; flt = { hour: null, fast: false, at: e ? hourOf(e, T) : null, can: false }; if (live) { flt.can = ask(e, { hour: flt.at }).n > 0; if (S.hour && flt.can) flt.hour = flt.at; flt.fast = S.fast; } q = e ? ask(e, flt) : null; if (!live) S.hit = null;
    if (live && q.n) {
      const X = drawn(e, q), hit = e.tt != null && e.tt <= T, to = hit ? [e.tc, (e.tt - e.tc) / 60] : [T + 150, -2.5], key = q.key + (S.rnd ? '|r' : ''); if (!anc || anc.id !== e.id || ch.still || jump) anc = { id: e.id, t: to[0], m: to[1] }; else { const k = 1 - Math.exp(-dt * 7); anc.t = hit && Math.abs(anc.t - to[0]) > 1 ? mix(anc.t, to[0], k) : to[0]; anc.m = Math.abs(anc.m - to[1]) > .02 ? mix(anc.m, to[1], k) : to[1]; if (anc.t !== to[0] || anc.m !== to[1]) app.need(); }
      if (S.hit && !X.pick.includes(S.hit.i)) S.hit = null; fan.show(key, { y: X.y, idx: X.idx, pick: X.pick, share: X.share }); const over = st.phase === 'done'; Object.assign(fan.at, { t0: anc.t, m0: anc.m, px: e.px, up: e.up, now: (T - anc.t) / 60, dim: st.phase === 'far' ? .7 : st.phase === 'near' ? .85 : 1, done: over, win: over && e.end != null ? (e.end > 0 ? 1 : -1) : 0, hit: !!S.hit });
    } else { fan.show(null); anc = null; }
    fan.veil = live ? 1 : 0; ch.opts.rays = !live; const run = live && e.tc != null && T >= e.tc; ch.candleAt = run ? (b) => (b.t < e.tc ? 1 : b.t < e.te ? .24 : .5) : null; ch.glowAt = run ? (b) => (b.t < e.tc ? 1 : b.t < e.te ? .10 : .3) : null;      // the hour's own candles step back behind today's thread
    chips(T); camera(T, dt, live); app.say(words(T)); panel(T, now);
  }
  const need = () => { if (fan && app) app.need(); };
  function setBar(b) { if (!b && !S.bar) return; S.bar = b; barMs = performance.now(); if (app) app.ch.mark(b); }

  // ---------------------------------------------------------------- the camera: the level and the next hour fill the picture, now stands left of the middle
  const nu = [0, 0, 0], nd = [0, 0, 0];
  function moved(ch) { if (S.auto && own && !ch.follows && ['t0', 't1', 'p0', 'p1'].some((k) => Math.abs(ch.view[k] - own[k]) > (k[0] === 't' ? 2 : .5))) free(ch); }   // a finger moved the chart: leave it there and show the way back
  function free(ch) { S.auto = false; own = null; ch.away(true); }
  function back() { S.auto = true; own = goal = null; }
  function camera(T, dt, live) {
    const ch = app.ch, P = ch.plot, e = st.e; moved(ch); if (!S.auto) return;
    if (!live) { own = goal = null; if (!ch.follows) ch.follow(true, { span: null, at: ch.big ? .78 : .64 }); const n = st.open[0]; ch.keep = n ? [n.px] : null; return; }
    const big = ch.big, hour = big ? clamp(P.w * .36, 260, 420) : P.w * .45, gate = big ? 104 : 46, span = P.w / hour * 3600, A = anc ? anc.t : e.tc != null && T >= e.tt ? e.tc : T + 150, t0 = A - (P.w - hour - gate) / P.w * span, t1 = t0 + span, X = drawn(e, q), n = X.ends.length;
    // what must be seen: [price, free pixels above or below it]: the fan, the candles before the hour, the candles inside it
    const w = ch.tf * 60; nu[0] = nd[0] = e.px; nu[1] = nd[1] = nu[2] = nd[2] = -1; for (const b of ch.bars()) if (b.t + w > t0 && b.t < t1) { const k = b.t + w > A + 600 ? 2 : 1; if (nu[k] < 0 || b.h > nu[k]) nu[k] = b.h; if (nd[k] < 0 || b.l < nd[k]) nd[k] = b.l; }
    if (n) { const a = X.ends[Math.floor(n * .07)], b = X.ends[Math.min(n - 1, Math.floor(n * .93))], r = Math.max(-a, b, st.N * .8); nu[0] = e.px + r; nd[0] = e.px - r; }
    if (S.hit) { const s = e.up ? 1 : -1; for (let k = 0; k < 13; k++) { const p = e.px + s * X.y[S.hit.i * 13 + k]; nu[0] = Math.max(nu[0], p); nd[0] = Math.min(nd[0], p); } }
    let lo = nd[0], hi = nu[0]; const pu = [big ? 44 : 40, 26, big ? 62 : 58], pd = [30, chip.hidden ? 20 : 54, big ? 40 : 36]; for (let i = 0; i < 6; i++) { const s = (hi - lo) / P.h; let h = -1e9, l = 1e9; for (let k = 0; k < 3; k++) if (nu[k] > 0) { h = Math.max(h, nu[k] + pu[k] * s); l = Math.min(l, nd[k] - pd[k] * s); } hi = h; lo = l; }
    if (goal && goal.id === e.id && !ch.still && lo >= goal.lo && hi <= goal.hi && goal.hi - goal.lo < (hi - lo) * 1.18) { lo = goal.lo; hi = goal.hi; } goal = { id: e.id, lo, hi };
    const v = own || Object.assign({}, ch.view), k = ch.still ? 1 : 1 - Math.exp(-dt * 4.6), to = { t0, t1, p0: lo, p1: hi }, o = {}; let off = 0; for (const i in to) { o[i] = mix(v[i], to[i], k); off = Math.max(off, Math.abs(o[i] - to[i]) / (i[0] === 't' ? span : hi - lo)); } if (off < .0006) Object.assign(o, to); else app.need();
    own = o; ch.fit(Object.assign({}, o), 0); own = Object.assign({}, ch.view);
  }

  // ---------------------------------------------------------------- the one line. It holds the answer and stands still: moving numbers live in the panel
  const luck = (r) => (r.luck ? 'No edge.' : 'More than luck.');
  function words(T) {
    const e = st.e, big = app.ch.big, fit = (a) => a.find((t) => t.length <= (big ? 118 : 92)) || a[a.length - 1];
    if (S.bar) { const w = app.ch.tf * 60, b = app.ch.bars().find((x) => x.t === S.bar.t); if (b) { const m = b.c - b.o; return `The ${hm(b.t)} candle${b.forming ? ', still open' : w > 300 ? ` (${w / 60 === 60 ? '1 hour' : w / 60 + ' minutes'})` : ''}: NQ ${Math.abs(m) < .125 ? 'ended where it began.' : `${m > 0 ? 'rose' : 'fell'} ${pts(m)}, ${usd(m)} on one micro.`}`; } }
    if (S.hit && st.live) { const X = drawn(e, q), y = X.y[S.hit.i * 13 + 12], d = longDate(X.date(S.hit.i)), w = Math.abs(y) < .125 ? 'right at it' : `${pts(y)} ${side(e, y)} it, ${usd(y)} on one micro`; return fit([`${d}: one hour after ${S.rnd ? 'reaching a random price' : 'the first touch'}, NQ was ${w}.`, `${d}: one hour later NQ was ${w}.`]); }
    if (st.over && !st.picked) { const o = st.ran.filter((x) => x.end != null), p = o.filter((x) => x.end > 0).length, b = o.length - p; return o.length ? `The recorded day is over. Of ${o.length} first touches, ${num(p)} went past and ${num(b)} came back.` : 'The recorded day is over. NQ touched none of its levels.'; }
    if (!e) return 'NQ has touched every level it knows today.'; const l = the(e), n = cap(e.name);
    if (st.phase === 'gone') return e.id[0] === 'p' ? `NQ opened the night already past ${l}, so there is no first touch to count.` : `NQ was past ${l} at once, so there is no first touch to count.`; if (st.phase === 'late') return `NQ touched ${l} after 4 PM. Less than an hour is left, so it is not counted.`;
    if (!st.live) return `No new level is near. The closest is ${l}.`;
    if (st.phase === 'done') { if (e.end == null) return 'The recording ends before this hour was over.'; const w = Math.abs(e.end) < .125 ? 'right at' : `${pts(e.end)} ${side(e, e.end)}`, k = e.end > 0 ? 'went past' : 'came back', c = q.enough && !S.rnd ? `, like ${f0(e.end > 0 ? q.past : q.back)} of ${f0(q.n)} before` : ''; return fit([`One hour later NQ was ${w} ${l}. It ${k}${c}.`, `One hour later: ${w} ${l}. It ${k}${c}.`, `One hour later: ${w} ${l}. It ${k}.`]); }
    const p = Math.round(q.pct), r = Math.round(q.base.pct);
    if (S.rnd) return q.enough ? fit([`These threads start at random prices. Past ${r} of 100 times, ${l} ${p}. ${luck(q)}`, `Random prices now: past ${r} of 100 times, ${l} ${p}. ${luck(q)}`]) : 'These threads start at random prices. Too few real cases to compare.';
    const o = st.also.filter((x) => x.up === e.up), too = o.length ? `, ${joined(o)} too` : '', tail = [`Past ${p} of 100 times, a random price ${r}. ${luck(q)}`, `Past ${p} of 100, random ${r}. ${luck(q)}`], few = q.n ? [`Only ${f0(q.n)} past ${q.n === 1 ? 'touch fits' : 'touches fit'}, too few to say.`] : ['No past touch fits both filters.'], T2 = q.enough ? tail : few;
    if (st.phase === 'near') return fit([`NQ is close to ${l}. ${T2[0]}`, `Close to ${l}. ${T2[0]}`, `Close to ${l}. ${T2[T2.length - 1]}`]);
    if (st.phase === 'far') return fit([`NQ has not touched ${l} yet. ${T2[0]}`, `${n} is not touched yet. ${T2[T2.length - 1]}`]);
    return fit([`${n} touched${too}. ${T2[0]}`, `${n} touched${too}. ${T2[T2.length - 1]}`, `${n} touched. ${T2[0]}`]);
  }
  function verdict() {
    if (!q.n) return ['Too few to say.', 'No past touch fits both filters.']; if (!q.enough) return ['Too few to say.', q.n < L.MIN ? `Only ${f0(q.n)} fit${q.n === 1 ? 's' : ''}, ${L.MIN} are needed.` : 'Too few random prices.'];
    const g = Math.round(q.pct) - Math.round(q.base.pct), a = Math.abs(g); if (!q.luck) return ['More than luck.', `${a} in 100 ${g > 0 ? 'more' : 'fewer'} went past.`]; return ['No edge.', a <= 1 ? 'Random prices did the same.' : `${a} in 100 apart, and luck makes up to ${Math.max(a, Math.round(q.luckGap))}.`];
  }

  // ---------------------------------------------------------------- the panel: past, random price, today. In quiet hours: the day so far
  const HOW = `<h3>On the chart</h3><p class="t">Tap a thread to see its day, or a candle to see what it did. Tap a level's name, its price or its row here to ask about it. Press and hold to read a price and a time.</p><h3>How it is counted</h3><p class="t">Only the first touch of a level in a session counts. The hour starts when the 5-minute candle that touched it closes. Past means NQ was beyond the level 60 minutes later, back means it was not. The glow is every one of those hours. The clear threads are <span class="nk"></span> of them, picked evenly from the worst to the best, and the bars on the right count where all of them ended. A random price lies just as far away, on the same side, at the same time of day, on the 60 sessions around each touch. Fast arrival means the candle was at least 1.5 times its usual size. The counts never include the day on the screen or any later day. They tell what happened, not what will happen.</p>`;
  function build() {
    app.panel.innerHTML = `<div class="fan"><div class="tri"><div class="lb"><h4></h4><p><b></b><i></i></p><small></small></div><div class="rb"><h4>Random price</h4><p><b></b><i></i></p><small></small></div><div class="tb"><h4></h4><p><b><span></span><span class="f"></span></b><i></i></p><small></small></div></div><div class="vd"><b></b><span></span></div><div class="usd"></div><div class="chips"><button data-c="hour"><span></span></button><button data-c="fast"><span>Fast arrival</span></button><button data-c="rnd"><span>Random price</span></button></div></div>
<div class="qt"><div><b></b><span></span></div><button class="nx">Next touch</button></div><div class="list"></div><p class="t touch"></p>${HOW}`;
    const p = app.panel, tri = [...p.querySelectorAll('.tri>div')].map((d) => ({ d, h: $(d, 'h4'), b: $(d, 'b'), i: $(d, 'i'), s: $(d, 'small') })); B = { fan: $(p, '.fan'), lb: tri[0], rb: tri[1], tb: tri[2], vd: $(p, '.vd'), usd: $(p, '.usd'), chips: [...p.querySelectorAll('.chips button')], qt: $(p, '.qt'), nx: $(p, '.nx'), list: $(p, '.list'), touch: $(p, '.touch'), nk: $(p, '.nk') }; keys = {}; put(B.nk, String(app.ch.big ? 56 : 44));
    $(p, '.chips').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; const k = b.dataset.c; S[k] = !S[k]; S.hit = null; setBar(null); need(); }; B.nx.onclick = nextTouch;
    B.list.onclick = (e) => { const b = e.target.closest('button'); if (b) pick(b.dataset.id); };
  }
  const put = (el, t) => { if (el._t !== t) { el._t = t; el.textContent = t; } };
  function panel(T, now) {
    const e = st.e, live = st.live, k0 = [app.dayId, live, st.phase, e && e.id, st.over, S.hour, S.fast, S.rnd, flt.at, flt.can].join('|');
    if (k0 !== keys.a) {
      keys.a = k0; slowMs = 0; if (keys.live !== live) { keys.live = live; app.panel.scrollTop = 0; } B.fan.hidden = !live; app.panel.classList.toggle('quiet', !live); B.nx.hidden = live || st.over;
      if (live) {
        const [v, w] = verdict(), few = !q.enough; put(B.lb.h, fitName(cap(e.name))); put(B.lb.b, few ? f0(q.n) : Math.round(q.pct) + ''); put(B.lb.i, few ? '' : 'in 100'); put(B.lb.s, few ? (q.n === 1 ? 'past touch' : 'past touches') : `went past, of ${f0(q.n)}`);
        const rn = q.base.n >= L.MIN; put(B.rb.b, rn ? Math.round(q.base.pct) + '' : f0(q.base.n)); put(B.rb.i, rn ? 'in 100' : ''); put(B.rb.s, rn ? `of ${f0(q.base.n)} tries` : 'tries, too few'); B.lb.d.classList.toggle('few', few); B.rb.d.classList.toggle('few', !rn); B.lb.d.classList.toggle('on', !S.rnd); B.rb.d.classList.toggle('on', S.rnd);
        put(B.vd.firstChild, v); put(B.vd.lastChild, w); put(B.usd, q.enough ? `One micro: half ended from ${usd0(q.q25)} ${pastBack(q.q25)} to ${usd0(q.q75)} ${pastBack(q.q75)}.` : q.n ? `All ${q.n} are drawn. Tap a thread to see its day.` : 'Turn a filter off to see them again.');
        B.chips[0].hidden = !flt.can; put(B.chips[0].firstChild, 'Only ' + L.hourName(flt.at)); B.chips.forEach((b, i) => b.setAttribute('aria-pressed', [S.hour, S.fast, S.rnd][i])); put(B.nk, String(drawn(e, q).pick.length));
        const hit = e.tt != null && e.tt <= T, o = st.also.filter((x) => x.up === e.up).map(the), z = e.size, since = hm(e.from).replace(':00', ''); B.touch.hidden = !hit; if (hit) put(B.touch, `NQ came to ${M.px(e.px)} at ${hm(e.tm)}${o.length ? `, in the same candle as ${listOf(o)}` : ''}. ${e.tm - e.from < 60 ? 'That is the first minute after this level was complete' : `That is the first touch since ${since}, when ${e.id[0] === 'p' ? 'this session began' : 'this level was complete'}`}.${T < e.tc || z == null ? '' : ` The candle was ${z.toFixed(1)} times its usual size, ${e.fast ? 'a fast arrival.' : 'not a fast arrival.'}`}`);
      } else B.touch.hidden = true;
    }
    // numbers that move: at most twice a second while the day plays, exact as soon as it stands still
    const calm = app.playing && !app.ch.still; if (calm && now - slowMs < 480) { if (!timer) timer = setTimeout(() => { timer = 0; need(); }, 500); return; } slowMs = now; if (live) today(T, calm); list(T, calm);
  }
  const fitName = (t) => (t.length > 16 ? brief(t) : t);
  function today(T, calm) {
    const e = st.e, x = B.tb, g = calm ? Math.round(st.gap) : st.gap, n = Math.floor((T - e.tc) / 60), show = (y) => { const z = calm ? Math.round(Math.abs(y)) : tick(y); return [z.toLocaleString('en-US'), z ? pastBack(y) : '', z ? `points, ${money(z * 2)}` : 'right at the level']; }; let h, v;
    if (st.phase === 'touch') { h = 'Hour starts at'; v = [hm(e.tc, false), hm(e.tc).slice(-2), `touched ${hm(e.tm, false)}`]; } else if (st.phase === 'run') { h = n < 1 ? 'Today, starting' : `Today, ${n} min in`; v = show(-g); } else if (st.phase === 'done') { h = 'Today, the result'; v = e.end == null ? ['', '', 'not recorded'] : show(e.end); if (e.end != null) { v[0] = pn(e.end); v[2] = tick(e.end) ? `points, ${usd(e.end)}` : v[2]; } } else { h = 'Today, still to go'; const z = Math.max(0, calm ? g : tick(g) * Math.sign(g || 1)); v = [z.toLocaleString('en-US'), '', `points, ${money(z * 2)}`]; }
    put(x.h, h); { const k = v[0].indexOf('.'); put(x.b.firstChild, k < 0 ? v[0] : v[0].slice(0, k)); put(x.b.lastChild, k < 0 ? '' : v[0].slice(k)); } put(x.i, v[1]); put(x.s, v[2]); x.d.classList.toggle('past', v[1] === 'past'); x.d.classList.toggle('bk', v[1] === 'back');
  }
  function row(x, T, calm) {                                                      // one line about today at this level
    const r = (v) => (calm ? f0(Math.abs(v)) : pn(v)), m = (v) => (calm ? '$' + f0(Math.round(Math.abs(v)) * 2) : usd(v)), g = x.up ? x.px - st.last : st.last - x.px, w = (y) => `<u class="${y > 0 ? 'p' : 'b'}">${r(y)} ${pastBack(y)}</u>`;
    if (H.past(x, T)) return x.id[0] === 'p' ? 'NQ opened the night past it' : 'NQ was past it at once'; if (x.tt == null || x.tt > T) return `${r(g)} points ${x.up ? 'above' : 'under'}, ${m(g)}`; const t = hm(x.tm); if (x.late) return `${t}, too late to count`; if (T < x.tc) return `${t}, the hour starts ${hm(x.tc, false)}`;
    if (T < x.te) return st.over ? `${t}, the recording ends first` : `${t}: ${w(-g)}, ${Math.max(1, Math.ceil((x.te - T) / 60))} min left`; return x.end == null ? `${t}, not recorded` : `${t}: <u class="${x.end > 0 ? 'p' : 'b'}">${pn(x.end)} ${pastBack(x.end)}</u>, ${usd(x.end)}`;
  }
  function list(T, calm) {
    const K = st.known, hit = (x) => x.tt != null && x.tt <= T, g = (x) => (H.past(x, T) ? 1e6 : Math.abs(x.px - st.last)), A = K.slice().sort((a, b) => (hit(b) - hit(a)) || (hit(a) ? b.tt - a.tt : g(a) - g(b))), done = st.ran.filter((x) => T >= x.te && x.end != null), p = done.filter((x) => x.end > 0).length, b = done.length - p, on = st.ran.length - done.length;
    const Q = A.map((x) => ask(x, flt)), sure = Q.filter((r) => r.enough), win = sure.filter((r) => !r.luck).length, none = !sure.length ? 'Too few cases for any level.' : win ? `${win} of ${sure.length} levels ${win === 1 ? 'differs' : 'differ'} from random by more than luck.` : sure.length === 1 ? 'The one level with enough cases does not beat a random price.' : `None of ${sure.length === A.length ? '' : 'the '}${sure.length}${sure.length === A.length ? '' : ' with enough cases'} beats a random price.`;
    const head = !st.ran.length ? 'No level touched yet' : done.length ? `${p ? p + ' went past' : ''}${p && b ? ', ' : ''}${b ? b + ' came back' : ''}${on ? `, ${on} still open` : ''}` : `${on} ${on === 1 ? 'hour is' : 'hours are'} running`; put(B.qt.firstChild.firstChild, (st.over ? 'The whole day: ' : 'Today: ') + head[0].toLowerCase() + head.slice(1)); put(B.qt.firstChild.lastChild, none);
    const html = A.map((x, i) => { const r = Q[i]; return `<button class="lv${x === st.e && st.live ? ' on' : ''}" data-id="${x.id}"><span><b>${esc(cap(x.name))}</b><small>${row(x, T, calm)}</small></span><span class="r"><em>${r.enough ? `<strong>${Math.round(r.pct)}%</strong> of ${f0(r.n)} past` : r.n ? `${f0(r.n)}, too few` : 'no case'}</em><small>${r.enough ? `random ${Math.round(r.base.pct)}%` : ''}</small></span></button>`; }).join(''); if (html !== keys.list) { keys.list = html; B.list.innerHTML = html; }
  }
  function pick(k) { S.pick = S.pick === k ? null : k; S.hit = null; setBar(null); back(); app.panel.scrollTop = 0; need(); }
  /** "Next touch" is there whenever nothing is being counted, so it never tells whether a touch will come. It jumps to four minutes before the next first touch. If that is closer, the day simply plays on. No touch left: the end of the day */
  function nextTouch() { const n = H.next(D, app.T); S.pick = S.hit = null; setBar(null); back(); if (n) { if (n.to != null) app.seek(n.to); app.play(); } else { app.pause(); app.seek(D.M.t1); } need(); }

  // ---------------------------------------------------------------- one chip on the chart: an older hour that still runs, or the way back from a picked level
  function chips() {
    const ch = app.ch, P = ch.plot, o = S.pick ? null : st.others[0]; let t = null; if (S.pick) { t = '‹ Back'; chipDo = () => pick(S.pick); } else if (o && st.live) { const m = Math.max(1, Math.ceil((o.te - app.T) / 60)); t = `${ch.big ? cap(o.name) : brief(cap(o.name))}${ch.big ? ', ' : '\n'}${m} min left`; chipDo = () => pick(o.id); }
    if (chip.hidden !== !t) chip.hidden = !t; if (!t) return; const y = Math.round(P.y + P.h - 45) + 'px'; if (chip.style.top !== y) chip.style.top = y; if (chip.firstChild._t !== t) { put(chip.firstChild, t); chip.setAttribute('aria-label', S.pick ? 'Back' : t.replace('\n', ', ')); chip.classList.toggle('two', t.includes('\n')); chipW = chip.offsetWidth; }
  }

  // ---------------------------------------------------------------- the picture on top of the light. First every word gets its place, then everything is drawn
  let W = [], taken = [], cuts = [], pic = null, chipW = 0, step = .016; const bins = new Float32Array(256);
  /** how bad a place is: on another word 4000, on a candle 300 and more, on a faded candle of the hour 70, on today's thread 11 for each 7 pixels of it, across a vertical line 30 */
  function bad(ch, x, y, w, h) {
    const P = ch.plot; if (x < P.x + 1 || x + w > P.x + P.w - 1 || y < P.y || y + h > P.y + P.h) return 1e6; let c = 0; for (const b of taken) if (b[0] < x + w && b[2] > x && b[1] < y + h && b[3] > y) c += 4000;
    const a = Math.max(0, Math.floor(x)), e = Math.min(ch.occN - 1, Math.ceil(x + w)), A = ch.occT, B = ch.occB, f0 = pic && pic.path ? pic.fade[0] : 1e9, f1 = pic && pic.path ? pic.fade[1] : 0; let n = 0, m = 0; for (let i = a; i <= e; i++) if (A[i] < y + h + 1 && B[i] > y - 1) { if (i >= f0 && i < f1) m++; else n++; } if (n) c += 300 + n * 5; if (m) c += 70 + m * 2; for (const v of cuts) if (v > x - 2 && v < x + w + 2) c += 30;
    if (pic && pic.line) { const Z = pic.line; let k = 0; for (let i = 0; i < Z.length; i += 2) if (Z[i] > x - 3 && Z[i] < x + w + 3 && Z[i + 1] > y - 3 && Z[i + 1] < y + h + 3) k++; c += k * 11; } return c;
  }
  /** o.spots(w, h) = places [x, middle y, how unwelcome, its name]. The best one wins. A word rests where it is until another place is clearly better, then it glides there; o.ax / o.ay = the point it is tied to.
      must = it never drops out. Any other word that lost its place stays away for a moment, so nothing blinks. A new word fades in and finds its place while it can hardly be seen */
  function word(ch, key, text, o) {
    const now = performance.now(), z = o.size || 13, f = C.font(z, o.weight || 600), w = Math.ceil(ch.labels.width(text, f)) + 12, h = z + 8, Q = o.spots(w, h); let m = mem.get(key), k = -1, best = 1e9, mine = -1, cost = 1e9; const fresh = !m || ch.still || ch.frameNo - m.no > 2;
    for (let i = 0; i < Q.length; i++) { const c = bad(ch, Q[i][0], Q[i][1] - h / 2, w, h) + (Q[i][2] || 0), d = c - (!fresh && Q[i][3] === m.k ? 60 : 0); if (!fresh && Q[i][3] === m.k) { mine = i; cost = c; } if (d < best) { best = d; k = i; } }
    if (mine >= 0 && k !== mine && cost < 290 && now - m.t < 1400) { k = mine; best = cost; } if (k < 0) return null; if (!o.must) { if (fresh && m && !ch.still && now - m.off < 1500) return null; if (best > (fresh ? 60 : 240)) { if (m) m.off = now; return null; } }
    const P = ch.plot, ax = o.ax || 0, ay = o.ay || 0, tx = clamp(Q[k][0], P.x + 2, P.x + P.w - w - 2), ty = clamp(Q[k][1] - h / 2, P.y + 1, P.y + P.h - h - 1), id = Q[k][3]; if (!m) mem.set(key, m = {}); if (fresh) Object.assign(m, { k: id, ox: tx - ax, oy: ty - ay, a: ch.still || o.alpha != null ? 1 : 0, t: now, off: 0 }); else { if (m.k !== id) { m.k = id; m.t = now; } const q = m.a < .45 ? 1 : 1 - Math.exp(-step * 10), dx = tx - ax - m.ox, dy = ty - ay - m.oy; m.ox += dx * q; m.oy += dy * q; m.a = Math.min(1, m.a + step * 5); if (Math.abs(dx) + Math.abs(dy) > .3 || m.a < 1) app.need(); } m.no = ch.frameNo;
    const x = ax + m.ox, y = ay + m.oy, r = { key, x, y, w, h, text, f, color: o.color || '#eef6ff', a: (o.alpha == null ? 1 : o.alpha) * m.a, to: null, at: Q[k], over: best > 299 }; W.push(r); { const q = o.room || 0; taken.push([tx - 2 - q, ty - 1 - q, tx + w + 2 + q, ty + h + 1 + q]); } if (o.id) boxes.push([o.id, x, y, x + w, y + h]); return r;
  }
  const wide = (P, y) => y > P.y - 8 && y < P.y + P.h + 8;
  /** which levels may be drawn: with an open fan only the next one above and below the one on stage, else all of them. Levels closer than 9 pixels share one name */
  function shown(ch) {
    const P = ch.plot, e = st.live ? st.e : null, V = st.known.filter((x) => x !== e && wide(P, ch.y(x.px))), G = []; for (const x of V.sort((a, b) => b.px - a.px)) { const y = ch.y(x.px), g = G.find((o) => o.up === x.up && Math.abs(o.y - y) < 9); if (g) g.L.push(x); else G.push({ L: [x], y, up: x.up, from: x.from }); }
    if (!e) return G; const y0 = ch.y(e.px), up = G.filter((o) => o.y < y0 - 22).pop(), dn = G.find((o) => o.y > y0 + 22); return [up, dn].filter(Boolean);
  }
  /** the day itself from the touch on, minute by minute; every fifth minute is the close of the drawn candle */
  function path(e, T) {
    const m = D.M.mins, end = Math.min(T, e.te), k = e.id + Math.floor(end / 60); let c = e._p; if (!c || c.k !== k) { const X = [e.tt], Y = [e.px]; for (let i = Math.max(0, D.M.minAt(e.tt)); i < m.length; i++) { const t = m[i].t + 60; if (t <= e.tt) continue; if (t > end) break; const b = t % 300 ? null : D.M.bars[D.M.slot[(t - 300 - D.M.t0) / 300]]; X.push(t); Y.push(b ? b.c : m[i].c); } c = e._p = { k, X, Y }; }
    return c;
  }
  function layout(ch) {
    const P = ch.plot, T = app.T, e = st.live ? st.e : null, xn = ch.x(Math.min(T, ch.now)), end = P.x + P.w, big = ch.big; moved(ch); W.length = taken.length = cuts.length = boxes.length = 0; pic = null; if (!chip.hidden) taken.push([P.x, P.y + P.h - 42, P.x + chipW + 6, P.y + P.h]);
    let cur = null; for (const [n, h, z] of M.SESSIONS) { const t = D.M.d0 + h * 3600, x = ch.x(t); if (t > T) continue; if (x > P.x && x < end) cuts.push(x); if (T < D.M.d0 + z * 3600) cur = [n === 'New York' ? 'New York hours' : n + ' hours', x]; } if (xn > P.x && xn < end) cuts.push(xn);
    if (e && fan.cur) {
      const X = drawn(e, q), hit = e.tt != null && e.tt <= T, t0 = anc.t, xg = ch.x(t0 + 3600), y0 = ch.y(e.px), sg = e.up ? -1 : 1, ky = P.h / (ch.view.p1 - ch.view.p0), op = clamp((fan.open - .55) / .4, 0, 1), done = st.phase === 'done', seen = xg > P.x + 40 && xg < end, xr = hit ? ch.x(e.tt) : ch.x(t0 + anc.m * 60), xs = ch.x(e.from); pic = { e, X, hit, t0, xg, y0, sg, ky, op, done, seen, xr, path: null, dot: null, fade: hit ? [ch.x(e.tc) - 1, ch.x(e.te)] : null }; if (seen) cuts.push(xg);
      if (hit && T > e.tt) { const tipT = Math.min(T, e.te), tipP = T >= e.te && e.end != null ? e.px + (e.up ? 1 : -1) * e.end : ch.last; pic.path = path(e, T); pic.tipT = tipT; pic.dot = [ch.x(tipT), ch.y(tipP)]; { const A = pic.path, Z = pic.line = []; let ax = ch.x(A.X[0]), ay = ch.y(A.Y[0]); for (let i = 1; i <= A.X.length; i++) { const bx = i < A.X.length ? ch.x(A.X[i]) : pic.dot[0], by = i < A.X.length ? ch.y(A.Y[i]) : pic.dot[1], n = Math.min(24, Math.ceil(Math.hypot(bx - ax, by - ay) / 7)); for (let j = 1; j <= n; j++) Z.push(mix(ax, bx, j / n), mix(ay, by, j / n)); ax = bx; ay = by; } } taken.push([pic.dot[0] - 6, pic.dot[1] - 6, pic.dot[0] + 6, pic.dot[1] + 6]); }
      const dot = pic.dot, res = done && e.end != null; if (dot && !res && dot[0] > P.x && dot[0] < end && T > e.tc) { const left = dot[0] + 60 > (seen ? xg : end) - 4; word(ch, 'today' + left, 'Today', { must: true, room: 12, ax: dot[0], ay: dot[1], weight: 680, color: '#fff', spots: (w) => { const x = left ? dot[0] - 12 - w : dot[0] + 11; return [[x, dot[1] - 14, 0, 'a'], [x, dot[1] + 14, left ? 6 : 200, 'b']]; } }); }      // glued to its dot, always the same way
      if (xr > P.x + 20) {                                                         // the level's name: on its own line left of the touch, else above or below the touch with a thin guide line, else where the line begins
        const v0 = e.up ? -1 : 1, n = word(ch, 'main' + e.id, cap(e.name), { id: e.id, must: true, ax: xr, ay: y0, color: '#fff', weight: 650, spots: (w) => { const a = []; for (let i = 0, x = xr - 12 - w; i < 14; i++, x -= 13) a.push([Math.max(P.x + 2, x), y0, i * 2.4 + (x < xs - w * .3 ? 36 : 0), 'l' + i]); for (const d of [20, 30, 42, 54, 68, 84, 100, 120, 142]) for (const v of [v0, -v0]) for (const x of [xr - w + 9, P.x + 2]) if (x > P.x && x + w > xr - 2) a.push([x, y0 + d * v, 16 + d * .42 + (v === v0 ? 0 : 5), 'v' + d * v + (x > P.x + 2)]); if (xs - 6 - w > P.x) a.push([xs - 6 - w, y0, 24 + (xr - xs) * .5, 's']); return a; } });
        if (n && Math.abs(n.y + n.h / 2 - y0) > 13) n.to = [xr, y0]; if (n && hit && big) word(ch, 'at' + e.id, `Touched ${hm(e.tm)}`, { ax: n.x, ay: n.y, weight: 500, color: '#c3d2e4', spots: (w, h) => { const far = n.y + n.h / 2 < y0 - 13 ? -1 : 1, g = h / 2 + n.h / 2; return [[n.x + n.w - w, n.y + n.h / 2 + far * g, 0, 'a'], [n.x + n.w - w, n.y + n.h / 2 - far * g, 8, 'b']]; } });
      }
      if (seen && op > .02) {                                                      // the two counts stand right at the upper and the lower edge of the fan
        const n = X.ends.length, a = X.ends[Math.floor((n - 1) * .03)], b = X.ends[Math.ceil((n - 1) * .97)], top = y0 - (e.up ? b : -a) * ky, low = y0 + (e.up ? -a : b) * ky, z = big ? 17 : 15, pc = Math.round(q.base.pct), tx = S.rnd ? [`${pc}% went past`, `${100 - pc}% came back`] : [`${f0(q.past)} went past`, `${f0(q.back)} came back`];
        const r0 = word(ch, 'gate', big ? `One hour later, ${hm(hit ? e.te : t0 + 3600)}` : 'One hour later', { must: true, ax: xg, alpha: op, weight: 550, color: '#dbe9f8', spots: (w) => [[xg - 6 - w, P.y + 13, 0, 'a']] }), yT = Math.max(top - 14, r0.y + r0.h + 13), yB = Math.min(low + 14, P.y + P.h - 15);
        if (q.enough || !S.rnd) for (const [i, y, d] of [[e.up ? 0 : 1, yT, 1], [e.up ? 1 : 0, yB, -1]]) word(ch, 'n' + d, tx[i], { must: true, ax: xg, ay: y, alpha: op, size: z, weight: 680, color: i ? BACK : PAST, spots: (w) => { const s = []; for (let k = -12; k < 100; k += 8) { const v = y + k * d; if (v > r0.y + r0.h + 10 && v < P.y + P.h - 12) s.push([xg - 6 - w, v, Math.abs(k) * .5, k]); } return s; } });
      }
      if (dot && res && dot[0] > P.x && dot[0] < end) word(ch, 'res', `${pn(e.end)} ${pastBack(e.end)}, ${usd(e.end)}`, { must: true, ax: dot[0], ay: dot[1], size: 14, weight: 680, color: '#fff', spots: (w) => { const s = [], x = dot[0] - 12 - w; for (const d of [16, 26, 36, 48, 60, 74]) s.push([x, dot[1] - d, d * .5, -d], [x, dot[1] + d, d * .5 + 3, d]); return s; } });
      if (S.hit && X.pick.includes(S.hit.i)) { const o = S.hit.i * 13, XX = [ch.x(t0 + anc.m * 60)], YY = [y0]; for (let k = 0; k <= 12; k++) { XX.push(ch.x(t0 + k * 300)); YY.push(y0 + sg * X.y[o + k] * ky); } pic.pick = [XX, YY, X.y[o + 12] > 0 ? PAST : '#d6e2f2']; word(ch, 'hit' + S.hit.i, longDate(X.date(S.hit.i)), { must: true, ax: XX[13], ay: YY[13], color: pic.pick[2], weight: 650, spots: (w, h) => clear(XX, YY, w, h) }); }
    }
    // the other levels: each name on its own line. A level that finds no place for its name is not drawn at all; the list still has it
    const L = []; for (const o of shown(ch)) {
      const xs = ch.x(o.from), y = o.y, dy = [0, -7, 7, -13, 13, -20, 20]; if (y < P.y + 6 || y > P.y + P.h - 6) continue; const off = o.L.every((x) => H.past(x, T) || (x.tt != null && x.tt <= T)), full = cap(joined(o.L)), opt = { id: o.L[0].id, ax: e ? xn : 0, ay: y, weight: 550, color: off ? '#a9bacf' : '#d5e3f3' }; let r = null;
      if (e) { const a = Math.max(P.x, xs), sp = (w) => { const s = []; for (let x = xn - 12 - w, i = 0; i < 12; i++, x -= 14) if (x > a - 4) s.push([x, y, i, i]); return s; }; r = word(ch, 'l' + opt.id, full, Object.assign({ spots: sp }, opt)) || word(ch, 'b' + opt.id, brief(full), Object.assign({ spots: sp }, opt)); }
      else { const sp = (w) => { const s = []; if (end - w - 4 > xn + 5) for (const d of dy) s.push([end - w - 4, y + d, Math.abs(d), 'r' + d]); for (let x = xn - 12 - w, i = 0; i < 16; i++, x -= 16) if (x > Math.max(P.x, xs) + 2) s.push([x, y, 26 + i, 'l' + i]); return s; }; r = word(ch, 'l' + opt.id, full, Object.assign({ spots: sp }, opt)) || word(ch, 'b' + opt.id, brief(full), Object.assign({ spots: sp }, opt)); }
      if (r) { o.lab = r; L.push(o); }
    }
    { const d = W.find((r) => r.key.startsWith('today')); if (d) for (const r of W) if (r !== d) { const v = Math.min(r.x + r.w, d.x + d.w) - Math.max(r.x, d.x), u = Math.min(r.y + r.h, d.y + d.h) - Math.max(r.y, d.y); if (v > 0 && u > 0) r.a *= 1 - Math.min(1, Math.min(v, u) / 7); } }   // while "Today" runs past another word, that word steps back: two words are never read on top of each other
    st._g = L; if (cur) word(ch, 'ses', cur[0], { weight: 500, color: '#a9bacf', ax: Math.max(P.x + 4, cur[1] + 3), spots: () => [[Math.max(P.x + 4, cur[1] + 3), P.y + 13, 0, 'a']] });
  }
  function under(g, ch, dt) {                                                          // the lines of the levels, under the candles
    if (!st) return; step = clamp(dt || .016, .001, .05); layout(ch); const T = app.T, P = ch.plot, e = st.live ? st.e : null, xn = ch.x(Math.min(T, ch.now)), end = P.x + P.w;
    for (const [n, h] of M.SESSIONS) { const t = D.M.d0 + h * 3600, x = Math.round(ch.x(t)); if (t > T || x < P.x + 2 || x > end) continue; const q = g.createLinearGradient(0, P.y, 0, P.y + P.h); q.addColorStop(0, 'rgba(190,222,255,.30)'); q.addColorStop(.4, 'rgba(190,222,255,.07)'); q.addColorStop(1, 'rgba(190,222,255,.20)'); g.fillStyle = q; g.fillRect(x, P.y, 1, P.h); }
    for (const o of st._g) { ch.tag({ p: o.L[0].px, tone: 'dim', pri: 2 }); g.globalAlpha = o.lab.a; for (const x of o.L) { const y = Math.round(ch.y(x.px)), a = Math.max(P.x, ch.x(x.from)), hit = x.tt != null && x.tt <= T, b = hit ? Math.min(ch.x(x.tt), xn) : xn; g.fillStyle = `rgba(186,214,244,${H.past(x, T) ? .3 : .62})`; if (b > a) g.fillRect(a, y, b - a, 1); g.fillStyle = 'rgba(186,214,244,.34)'; const z = e ? xn : end; for (let k = Math.max(a, b) + 3; k < z; k += 7) g.fillRect(k, y, 3, 1); } } g.globalAlpha = 1;
    if (!e) return; ch.tag({ p: e.px, tone: 'ice', pri: 6 }); const y = Math.round(ch.y(e.px)); if (!wide(P, y)) return; const hit = e.tt != null && e.tt <= T, a = Math.max(P.x, ch.x(e.from)), b = hit ? Math.min(ch.x(e.tt), xn) : xn; if (b > a) { const q = g.createLinearGradient(0, y - 13, 0, y + 13); q.addColorStop(0, 'rgba(150,215,255,0)'); q.addColorStop(.5, 'rgba(170,224,255,.20)'); q.addColorStop(1, 'rgba(150,215,255,0)'); g.fillStyle = q; g.fillRect(a, y - 13, b - a, 26); g.fillStyle = '#f2f9ff'; g.fillRect(a, y - .75, b - a, 1.5); } g.fillStyle = 'rgba(226,241,255,.55)'; for (let k = Math.max(a, b) + 4; k < end; k += 9) g.fillRect(k, y - .5, 4, 1);
  }
  const TRAIL = [[11, .035], [7.5, .06], [4.8, .10], [3, .20], [1.5, 1]];
  function over(g, ch) {
    const P = ch.plot, T = app.T, e = st.live ? st.e : null, xn = ch.x(Math.min(T, ch.now)), yn = ch.y(ch.last), end = P.x + P.w, big = ch.big, hit = e && e.tt != null && e.tt <= T;
    if (pic) {
      const { X, t0, xg, y0, sg, ky, op, done, seen, xr, dot } = pic;
      if (seen) {                                                                  // one hour later: the gate, and how many ended at each price
        g.globalAlpha = op; const l = g.createLinearGradient(0, P.y, 0, P.y + P.h); l.addColorStop(0, 'rgba(205,232,255,0)'); l.addColorStop(.12, 'rgba(205,232,255,.42)'); l.addColorStop(.88, 'rgba(205,232,255,.42)'); l.addColorStop(1, 'rgba(205,232,255,0)'); g.fillStyle = l; g.fillRect(Math.round(xg), P.y, 1, P.h);
        const h = big ? 7 : 6, N = Math.min(255, Math.floor(P.h / h) + 1), o = ((y0 - P.y) % h + h) % h, w = Math.min(big ? 90 : 30, end - xg - 8), xb = xg + 5; bins.fill(0); let mx = 1; for (const v of X.ends) { const y = y0 + sg * v * ky - (v > 0 === e.up ? .01 : -.01), k = Math.floor((y - P.y - o) / h) + 1; if (k >= 0 && k <= N) { bins[k] += v > 0 ? X.w[0] : X.w[1]; if (bins[k] > mx) mx = bins[k]; } }
        for (let k = 0; k <= N; k++) { if (!bins[k]) continue; const y = P.y + o + (k - 1) * h, past = y + h / 2 < y0 === e.up, f = clamp((y - P.y - 6) / 30, 0, 1) * clamp((P.y + P.h - y) / 26, 0, 1), dim = !done || e.end == null ? 1 : e.end > 0 === past ? .9 : .35; g.globalAlpha = op * f * (T > e.te + 60 ? .5 : 1) * dim; g.fillStyle = past ? 'rgba(125,245,192,.86)' : 'rgba(150,176,200,.74)'; g.fillRect(xb, y + .75, Math.max(1.5, w * bins[k] / mx), h - 1.5); } g.globalAlpha = 1;
      }
      if (dot) {                                                                   // today: the same kind of thread, only brighter, with a glowing head
        const c = pic.path, n = c.X.length; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(ch.x(c.X[0]), ch.y(c.Y[0])); for (let i = 1; i < n; i++) g.lineTo(ch.x(c.X[i]), ch.y(c.Y[i])); if (pic.tipT > c.X[n - 1] + 1) g.lineTo(dot[0], dot[1]); g.strokeStyle = '#e2f4ff'; for (const [w, a] of TRAIL) { g.lineWidth = w; g.globalAlpha = a; if (a === 1) g.strokeStyle = '#fff'; g.stroke(); } g.globalAlpha = 1;
        const r = 15, l = g.createRadialGradient(dot[0], dot[1], 0, dot[0], dot[1], r); l.addColorStop(0, 'rgba(255,255,255,.9)'); l.addColorStop(.25, 'rgba(214,241,255,.38)'); l.addColorStop(1, 'rgba(160,220,255,0)'); g.fillStyle = l; g.fillRect(dot[0] - r, dot[1] - r, r * 2, r * 2); g.fillStyle = '#fff'; g.beginPath(); g.arc(dot[0], dot[1], 3.1, 0, 7); g.fill();
      }
      if (hit) { if (xr > P.x && xr < end) { g.strokeStyle = '#fff'; g.lineWidth = 1.6; g.beginPath(); g.arc(xr, y0, 5, 0, 7); g.stroke(); } } else { const r = 16, l = g.createRadialGradient(xr, y0, 0, xr, y0, r); l.addColorStop(0, `rgba(235,248,255,${.8 * op})`); l.addColorStop(1, 'rgba(160,220,255,0)'); g.fillStyle = l; g.fillRect(xr - r, y0 - r, r * 2, r * 2); }
      if (pic.pick) { const [XX, YY, c] = pic.pick; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(XX[0], YY[0]); for (let k = 1; k < 14; k++) g.lineTo(XX[k], YY[k]); for (const [w, a] of [[10, .07], [6, .13], [2.2, 1]]) { g.globalAlpha = a; g.lineWidth = w; g.strokeStyle = c; g.stroke(); } g.globalAlpha = 1; g.fillStyle = c; g.beginPath(); g.arc(XX[13], YY[13], 3.4, 0, 7); g.fill(); }
    }
    // now: the front line, brightest at the price
    if (xn > P.x && xn < end) { const l = g.createLinearGradient(0, yn - 170, 0, yn + 170), f = e && st.phase === 'done' ? .5 : 1; l.addColorStop(0, 'rgba(170,222,255,0)'); l.addColorStop(.5, `rgba(196,234,255,${.6 * f})`); l.addColorStop(1, 'rgba(170,222,255,0)'); g.fillStyle = l; g.fillRect(Math.round(xn), Math.max(P.y, yn - 170), 1, Math.min(P.y + P.h, yn + 170) - Math.max(P.y, yn - 170)); if (yn > P.y && yn < P.y + P.h && !(hit && T < e.te)) { const q = g.createRadialGradient(xn, yn, 0, xn, yn, 14); q.addColorStop(0, 'rgba(255,255,255,.9)'); q.addColorStop(.25, 'rgba(205,238,255,.36)'); q.addColorStop(1, 'rgba(160,220,255,0)'); g.fillStyle = q; g.fillRect(xn - 14, yn - 14, 28, 28); g.fillStyle = '#fff'; g.beginPath(); g.arc(xn, yn, 3, 0, 7); g.fill(); } }
    // the words, on small dark plates, last
    g.textAlign = 'left'; g.textBaseline = 'middle'; for (const r of W) { if (r.to) { const [x, y] = r.to, up = r.y + r.h < y; g.globalAlpha = r.a * .55; g.fillStyle = '#e6f3ff'; const a = up ? r.y + r.h + 1 : y + 7, b = up ? y - 7 : r.y - 1; if (b > a) g.fillRect(Math.round(clamp(x, r.x + 4, r.x + r.w - 4)), a, 1, b - a); } g.globalAlpha = r.a * (r.over ? .93 : .82); g.fillStyle = '#01040a'; g.beginPath(); g.roundRect(r.x, r.y, r.w, r.h, 6); g.fill(); g.globalAlpha = r.a; g.font = r.f; g.fillStyle = r.color; g.fillText(r.text, r.x + 6, r.y + r.h / 2 + .5); } g.globalAlpha = 1; return false;
  }
  /** the date of a chosen thread stands where the thread itself does not run: nearest free step above or below its end first */
  function clear(X, Y, w, h) { const x1 = X[13] - 9, x0 = x1 - w, hits = (d) => { const a = Y[13] + d - h / 2 - 2, b = a + h + 4; for (let k = 0; k < 13; k++) for (let j = 0; j <= 6; j++) { const x = mix(X[k], X[k + 1], j / 6), y = mix(Y[k], Y[k + 1], j / 6); if (x > x0 - 3 && x < x1 + 3 && y > a && y < b) return 1; } return 0; }; return [-17, 17, -32, 32, -48, 48, -66, 66].map((d, i) => [x0, Y[13] + d, hits(d) * 90 + i * 2, d]); }

  // ---------------------------------------------------------------- fingers. Left of now: candles. Right of now: threads. A level only by its name, its price or its row
  function tap(o) {
    const ch = app.ch, P = ch.plot, T = app.T, e = st.live ? st.e : null, had = S.hit || S.bar; let best = null; for (const [k, x0, y0, x1, y1] of boxes) { const px = Math.max(0, (44 - (y1 - y0)) / 2); if (o.x > x0 - 8 && o.x < x1 + 8 && o.y > y0 - px && o.y < y1 + px) { const d = Math.abs(o.y - (y0 + y1) / 2); if (!best || d < best[1]) best = [k, d]; } }
    if (!best && o.x > P.x + P.w) for (const x of e ? [e] : (st._g || []).map((g) => g.L[0])) { const d = Math.abs(ch.y(x.px) - o.y); if (d < 22 && (!best || d < best[1])) best = [x.id, d]; }
    if (best) { if (!(e && best[0] === e.id && !S.pick)) return pick(best[0]); }
    const xn = ch.x(Math.min(T, ch.now)); if (e && fan.cur && (o.x > xn + 2 || st.phase === 'done')) {
      const X = drawn(e, q), m = (o.t - anc.t) / 300; if (m > .2 && m <= 12.5) { const k = Math.min(11, Math.floor(m)), f = clamp(m - k, 0, 1), v = (o.p - e.px) * (e.up ? 1 : -1), ky = P.h / (ch.view.p1 - ch.view.p0); let b = -1, bd = 1e9; for (const i of X.pick) { const d = Math.abs(mix(X.y[i * 13 + k], X.y[i * 13 + k + 1], f) - v) * ky; if (d < bd) { bd = d; b = i; } }
        if (b >= 0 && bd < 18) { S.hit = S.hit && S.hit.i === b ? null : { i: b }; setBar(null); return need(); } }
    }
    if (o.x <= xn + 3 && o.bar && o.y > ch.y(o.bar.h) - 26 && o.y < ch.y(o.bar.l) + 26) { const same = S.bar && S.bar.t === o.bar.t; S.hit = null; setBar(same ? null : o.bar); return need(); }
    if (had) { S.hit = null; setBar(null); need(); }
  }

  function setDay(a) { app = a; D = days[a.dayId] || (days[a.dayId] = H.day(a.day)); S.pick = S.hit = null; setBar(null); back(); newest = null; stay = null; lastT = null; anc = null; keys = { live: keys.live }; mem.clear(); }
  Mix.modes.next = {
    id: 'next', name: 'Next', line: 'Every past first touch of a level, and the hour after it.',
    mount(a) {
      app = a; H = H || L.open(window.NEXT_HIST); fan = new window.NextFan(); setDay(a); const ch = a.ch; ch.opts.rays = false; ch.opts.now = false; ch.opts.sessions = false; ch.opts.cross = true; ch.grow = true; ch.heatDim = .9; build();
      chip = document.createElement('button'); chip.hidden = true; chip.className = 'm-next mchip'; chip.style.left = ch.plot.x + 2 + 'px'; chip.appendChild(document.createElement('span')); ch.host.appendChild(chip); chip.onclick = (x) => { x.stopPropagation(); if (chipDo) chipDo(); };
      home = [ch.back.parentNode, ch.back.style.cssText]; id('ctl').insertBefore(ch.back, id('speed')); ch.back.style.cssText = `flex:none;height:46px;padding:0 9px;margin:0 2px;border-radius:10px;color:#a6e1ff;font:650 13.5px ${C.FONT};white-space:nowrap;cursor:pointer`;      // "Back to now" stands beside the time slider here, never on the picture
      st = H.now(D, a.T, null); ch.addGL(fan.layer); ch.addLayer({ id: 'next-under', z: -1, draw: under }); ch.addLayer({ id: 'next-over', z: 5, draw: over }); ch.on('tap', tap); ch.on('free', () => free(ch)); ch.on('back', () => { S.pick = S.hit = null; setBar(null); back(); a.need(); }); a.pace = (T) => (D ? H.pace(D, T) : 1);
    },
    /** a day picked in the menu opens two minutes before its first touch of the regular session */
    start(a) { H = H || L.open(window.NEXT_HIST); const d = days[a.dayId] || (days[a.dayId] = H.day(a.day)), e = d.touches.find((x) => x.tt >= a.day.open); return e ? e.tt - 120 : null; },
    update, day(a) { setDay(a); }, resize() { back(); mem.clear(); keys = { live: keys.live }; if (chip) chip.style.left = app.ch.plot.x + 2 + 'px'; },
    unmount(a) { const ch = a.ch; if (home) { ch.back.style.cssText = home[1]; home[0].appendChild(ch.back); home = null; } if (chip) chip.remove(); ch.grow = false; clearTimeout(timer); timer = 0; chip = fan = own = null; S.pick = S.hit = S.bar = null; }
  };
  window.NextMode = { S, get st() { return st; }, get q() { return q; }, get H() { return H; }, get D() { return D; }, get fan() { return fan; }, get flt() { return flt; }, get anc() { return anc; }, get boxes() { return boxes; }, get words() { return W; }, get pic() { return pic; }, ask, drawn, path };
})(window.Mix);
