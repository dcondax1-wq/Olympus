/* TODAY DECK (dash9 2026-12-05): the NQ home's first screen as one 3D "Today" screen (todaydeck.css; markup #tdeck in nq/index.html).
   Reads ONLY the models nq.js already builds from the page's one feed read (window.NQ_DECK = { hero, goals, pay, bots }, event 'nq:deck'):
     hero  = nqdesk.hero(): today's closed $, open $, the PC's age + level, each account (balance, $ to pass / payout, room, open trade)
     goals = nqgoals.goals(): the funded account's first payout ($ shown by MFFU of the $ goal)
     pay   = payready.model(): the 7-day inactivity date (trade_by / idle_days); words from window.NQ_IDLETEXT (the payout cards' own)
     bots  = nqdesk.thinking(): LIT / ATLAS in a trade: the $ at the stop now (risk) and the $ at the target
   Never invents a number: a missing value is a dash or a plain "not in the PC report"; an old report says "PC off". GET nothing, send nothing;
   textContent only. 3D: the kit's dashfx (glass + deep + tilt + depth), loaded here ~1 s after the page's load. The stage (neon floor + orb) is CSS only.
   iPhone motion: only when the owner taps "Tilt 3D" (the permission prompt needs his tap); never asked on its own.
   Reduced motion: no count-up, no canvas, no lean. Test hook: window.TODAY_DECK = { draw(model), state() }. */
(function () {
  'use strict';
  var box = document.getElementById('tdeck');
  if (!box || box.__tdk) return; box.__tdk = 1;
  var $ = function (id) { return document.getElementById(id); };
  var still = false; try { still = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* motion ok */ }
  var BOT_ACCT = { lit: 'zlarior', atlas: 'atlas' };
  var S = { shown: null, drawn: 0, sig: '' };

  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function usd(v, sign) {
    var n = num(v); if (n === null) return '-';
    var a = Math.round(Math.abs(n)).toLocaleString('en-US');
    return (n < -0.5 ? '-$' : sign && n > 0.5 ? '+$' : '$') + a;
  }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function clear(n) { while (n && n.firstChild) n.removeChild(n.firstChild); }
  function nice(iso) {
    var t = Date.parse(iso + 'T12:00:00Z'); if (isNaN(t)) return iso;
    return new Date(t).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' });
  }

  // the big number counts from the last shown value to the new one (0.9 s, ease-out); the final text is exactly the hero's own text
  function countTo(node, to, finalText) {
    var from = S.shown; S.shown = to;
    if (still || to === null || from === to || typeof requestAnimationFrame !== 'function') { node.textContent = finalText; return; }
    var a = from === null ? 0 : from, t0 = performance.now(), D = from === null ? 1100 : 700;
    (function step(now) {
      var k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3);
      node.textContent = k < 1 ? usd(a + (to - a) * e, true) : finalText;
      if (k < 1 && S.shown === to) requestAnimationFrame(step);
    })(t0);
  }

  function pcPill(H) {
    var p = $('tdkPc'); if (!p) return;
    var lv = H.demo ? 'warn' : H.level === 'ok' ? 'ok' : H.level === 'warn' ? 'warn' : 'bad';
    var t = H.demo ? 'DEMO · example numbers'
      : H.ageS === null || H.ageS === undefined ? 'PC off · no report yet'
      : lv === 'ok' ? 'PC live · ' + H.ageText : lv === 'warn' ? 'PC slow · ' + H.ageText : 'PC off · last report ' + H.ageText;
    p.textContent = t; p.setAttribute('data-lv', lv); box.setAttribute('data-pc', lv);
  }

  function tradeOf(a, bots) {
    var bot = null;
    for (var i = 0; i < bots.length; i++) if (bots[i] && BOT_ACCT[bots[i].id] === a.key && bots[i].inTrade) bot = bots[i].inTrade;
    var nt = a.nt && a.nt.fresh ? a.nt : null;
    if (nt && nt.inTrade === false) return null;                          // NinjaTrader (fresh) says flat: no open trade, whatever the bot's record says
    var now = nt && num(nt.openUsd) !== null ? nt.openUsd : a.open ? num(a.open.now) : bot ? num(bot.now) : null;
    if (!a.open && !bot && !(nt && nt.inTrade)) return null;
    var side = (a.open && a.open.side) || (bot && bot.side) || '';
    var risk = bot ? num(bot.risk) : null, locked = bot ? num(bot.locked) : null, tgt = bot ? num(bot.target_usd) : null;
    var stopUsd = locked !== null && bot && bot.stopMoved ? locked : risk !== null ? -Math.abs(risk) : null;
    return { side: side, now: now, stop: stopUsd, tgt: tgt !== null ? Math.abs(tgt) : null };
  }

  function card(a, i, bots) {
    var tr = a.has || a.open ? tradeOf(a, bots) : null;
    var c = el('article', 'tdk-card' + (tr ? ' tdk-in' : '') + (a.has ? '' : ' none') + (a.old ? ' old' : ''));
    c.setAttribute('data-dfx', 'glass deep tilt depth'); c.setAttribute('data-dfx-depth', '7'); c.style.setProperty('--i', i);
    c.setAttribute('data-key', a.key || '');
    c.setAttribute('data-zoom', ''); c.setAttribute('data-zoom-title', a.name || 'Account'); c.tabIndex = 0;   // fx10: a tap zooms the panel open (olympus/zoomnav.js)
    var top = el('div', 'tdk-ct'), dot = el('i', 'tdk-dot ' + (a.dot || 'off')); dot.setAttribute('aria-hidden', 'true');
    top.appendChild(dot); top.appendChild(el('b', 'tdk-nm', a.name || 'Account'));
    if (a.stage) top.appendChild(el('span', 'tdk-stg', a.stage));
    c.appendChild(top);
    if (!a.has) {
      c.appendChild(el('span', 'tdk-none', tr ? 'Balance not in the PC report yet' : 'No PC numbers yet'));
    } else {
      c.appendChild(el('b', 'tdk-bal', a.balText || usd(a.balance)));
      c.appendChild(el('span', 'tdk-bk', (a.old ? 'last known ' : '') + (a.balKey || 'balance')));
      var ready = /ready|reached|passed/i.test(a.goalText || '');
      c.appendChild(el('span', 'tdk-goal' + (ready ? ' ready' : ''), a.goalText || 'no goal in the report'));
    }
    if (tr) {
      var g = el('div', 'tdk-tr');
      var s1 = el('span', 'now', (tr.side ? tr.side + ' ' : 'open ') + 'now'); s1.appendChild(el('b', null, usd(tr.now, true))); g.appendChild(s1);
      var s2 = el('span', 'stop', 'at stop'); s2.appendChild(el('b', null, tr.stop === null ? '-' : usd(tr.stop, true))); g.appendChild(s2);
      var s3 = el('span', 'tgt', 'at target'); s3.appendChild(el('b', null, tr.tgt === null ? '-' : usd(tr.tgt, true))); g.appendChild(s3);
      c.appendChild(g);
    }
    if (a.has) {
      var rm = el('div', 'tdk-room'), mll = num(a.mll), room = num(a.room);
      var f = room !== null && mll ? Math.max(0, Math.min(1, room / mll)) : num(a.roomFrac);
      var bar = el('span', 'tdk-rbar' + (f === null ? '' : f < 0.3 ? ' bad' : f < 0.6 ? ' warn' : '')); bar.setAttribute('aria-hidden', 'true');
      var fill = el('i'); fill.style.setProperty('--v', still || S.drawn ? String(f || 0) : '0'); fill.__v = f || 0; bar.appendChild(fill); rm.appendChild(bar);
      var rt = el('div', 'tdk-rt'), l = el('span', null, 'room '); l.appendChild(el('b', null, room === null ? '-' : usd(room))); rt.appendChild(l);
      rt.appendChild(el('span', null, mll ? 'of ' + usd(mll) : room === null ? 'not in the report' : ''));
      rm.appendChild(rt); c.appendChild(rm);
    }
    c.setAttribute('aria-label', (a.name || 'Account') + ': ' + (a.has ? (a.old ? 'last known ' : '') + (a.balKey || 'balance') + ' ' + (a.balText || '-') + ', ' + (a.goalText || 'no goal') +
      (num(a.room) !== null ? ', ' + usd(a.room) + ' room to the floor' : '') : 'no PC numbers yet') +
      (tr ? '; in a ' + (tr.side || '') + ' trade, ' + usd(tr.now, true) + ' now' + (tr.stop !== null ? ', ' + usd(tr.stop, true) + ' at the stop' : '') + (tr.tgt !== null ? ', ' + usd(tr.tgt, true) + ' at the target' : '') : ''));
    c.setAttribute('role', 'button');
    return c;
  }

  function milestones(M) {
    var ms = $('tdkMs'); if (!ms) return; clear(ms);
    var goals = Array.isArray(M.goals) ? M.goals : [], pay = Array.isArray(M.pay) ? M.pay : [];
    var g = null; for (var i = 0; i < goals.length; i++) if (goals[i] && goals[i].kind === 'payout' && goals[i].has) { g = goals[i]; break; }
    if (g && num(g.balance) !== null && num(g.goalAt)) {
      var f = Math.max(0, Math.min(1, g.balance / g.goalAt)), first = /^first/i.test(g.short || '');
      var m = el('div', 'tdk-m' + (num(g.left) !== null && g.left <= 0 ? ' warn' : '')), r = el('span', 'tdk-ring'); r.style.setProperty('--v', f.toFixed(3)); r.setAttribute('aria-hidden', 'true');
      m.appendChild(r);
      var t = el('span', 'tdk-mt', (g.name || 'Funded') + (first ? ' · first payout' : ' · payout'));
      t.appendChild(el('b', null, usd(g.balance) + ' of ' + usd(g.goalAt)));
      t.appendChild(el('small', null, num(g.left) === null ? '' : g.left <= 0 ? 'ready to ask' : usd(g.left) + ' to go'));
      m.appendChild(t); m.setAttribute('role', 'img');
      m.setAttribute('aria-label', (g.name || 'Funded account') + (first ? ' first payout' : ' payout') + ': ' + usd(g.balance) + ' of ' + usd(g.goalAt) + ' (' + Math.round(f * 100) + '%)');
      ms.appendChild(m);
    }
    var p = null; for (var j = 0; j < pay.length; j++) if (pay[j] && /^\d{4}-\d{2}-\d{2}$/.test(String(pay[j].trade_by || ''))) { p = pay[j]; break; }
    if (p) {
      var idle = num(p.idle_days), left = idle === null ? null : 6 - Math.round(idle);
      var words = typeof window.NQ_IDLETEXT === 'function' ? window.NQ_IDLETEXT(p.trade_by, p.idle_days, nice) : null;
      var warn = words ? !!words.warn : left !== null && left <= 2;
      var m2 = el('div', 'tdk-m' + (warn ? ' warn' : ''));
      m2.appendChild(el('span', 'tdk-mi', left === null ? '7' : String(Math.max(0, left))));
      var t2 = el('span', 'tdk-mt', '7-day rule' + (p.name ? ' · ' + p.name : ''));
      t2.appendChild(el('b', null, left !== null && left <= 0 ? 'Trade TODAY' : 'Trade by ' + nice(p.trade_by)));
      t2.appendChild(el('small', null, left === null ? 'one filled trade keeps the profit' : left <= 0 ? '7 days without a trade wipes the profit' : left + ' day' + (left === 1 ? '' : 's') + ' left'));
      m2.appendChild(t2); if (words && words.text) m2.title = words.text;
      ms.appendChild(m2);
    }
  }

  function draw(M) {
    if (!M || !M.hero) return;
    var H = M.hero, bots = Array.isArray(M.bots) ? M.bots : [];
    box.setAttribute('data-state', 'ready');
    box.setAttribute('data-tone', H.tone || 'none');
    pcPill(H);
    var big = $('tdkBig');
    if (big) {
      var N3 = window.OlyNum;
      if (H.today === null || H.today === undefined) { S.shown = null; if (big.hasAttribute('data-num3d')) { big.removeAttribute('data-num3d'); big.__n3 = null; } big.textContent = 'No report yet'; big.className = 'tdk-big none'; }
      else if (N3 && !still && !(N3.off && N3.off()) && num(H.today) !== null) {   // fx10: the odometer (olympus/num3d.js, loaded on idle): digits roll, mint up / red down
        big.classList.remove('none'); big.classList.add('tdk-big'); S.shown = H.today;
        big.setAttribute('data-num3d-sign', ''); big.setAttribute('data-num3d-dec', Math.round(H.today) === H.today ? '0' : '2'); N3.set(big, H.today);
        if (!big.__n3w) N3.scan(big.parentNode);
      }
      else { big.className = 'tdk-big'; countTo(big, H.today, H.todayText); }
    }
    var sub = $('tdkSub');
    if (sub) sub.textContent = (H.today === null || H.today === undefined ? '' : (box.getAttribute('data-pc') === 'bad' && !H.demo ? 'closed $ at the last report' : 'closed today')
      + (H.nAcc ? ' · ' + H.nAcc + ' account' + (H.nAcc === 1 ? '' : 's') : '')) + (H.phase && H.phase.label ? (H.today === null || H.today === undefined ? '' : ' · ') + H.phase.label : '');
    var op = $('tdkOpen');
    if (op) { var has = num(H.openUsd) !== null; op.hidden = !has; op.textContent = has ? usd(H.openUsd, true) + ' open now · ' + H.openN + ' trade' + (H.openN === 1 ? '' : 's') : ''; }
    var hon = $('tdkHonest'); if (hon) hon.textContent = H.honest || '';
    // the account panels: only rebuilt when something on them changed (the deck redraws on every feed tick)
    var acc = (H.accts || []).filter(function (a) { return a && a.dot !== 'plan'; });
    var sig = JSON.stringify([(M.goals || []).map(function (g) { return g && g.kind === 'plan' ? g.key : 0; }), acc.map(function (a) { return [a.key, a.has, a.balText, a.goalText, a.room, a.mll, a.dot, a.old, a.open && a.open.now, a.nt && [a.nt.fresh, a.nt.inTrade, a.nt.openUsd]]; }),
      bots.map(function (b) { return b && b.inTrade ? [b.id, b.inTrade.now, b.inTrade.risk, b.inTrade.target_usd, b.inTrade.locked] : 0; })]);
    var grid = $('tdkGrid');
    if (grid && sig !== S.sig) {
      S.sig = sig; clear(grid);
      acc.forEach(function (a, i) { grid.appendChild(card(a, i, bots)); });
      // accounts the plan has but the PC does not report yet (goals kind 'plan'): one honest small panel each, no numbers made up
      (Array.isArray(M.goals) ? M.goals : []).forEach(function (g, j) {
        if (!g || g.kind !== 'plan' || acc.some(function (a) { return a.key === g.key; })) return;
        var c = el('article', 'tdk-card plan'); c.setAttribute('data-dfx', 'glass deep depth'); c.setAttribute('data-dfx-depth', '7'); c.style.setProperty('--i', acc.length + j); c.setAttribute('data-key', g.key || '');
        var top = el('div', 'tdk-ct'), dot = el('i', 'tdk-dot off'); dot.setAttribute('aria-hidden', 'true'); top.appendChild(dot); top.appendChild(el('b', 'tdk-nm', g.name || 'Account')); top.appendChild(el('span', 'tdk-stg', 'plan'));
        c.appendChild(top); c.appendChild(el('span', 'tdk-goal', (g.big || '-') + (g.unit ? ' ' + g.unit : '')));
        c.appendChild(el('span', 'tdk-none', 'Not on the PC yet: no balance in the report'));
        c.setAttribute('role', 'group'); c.setAttribute('aria-label', (g.name || 'Account') + ': on the plan, not on the PC yet, ' + (g.big || '') + ' ' + (g.unit || ''));
        grid.appendChild(c);
      });
      if (!acc.length) grid.appendChild(el('p', 'tdk-none', 'The PC report has no account lines yet.'));
      if (!S.drawn && !still) {
        box.classList.add('in');
        requestAnimationFrame(function () { requestAnimationFrame(function () {
          grid.querySelectorAll('.tdk-rbar > i').forEach(function (f) { f.style.setProperty('--v', String(f.__v)); });
        }); });
      }
      if (window.OLYMPUS_DASHFX) { try { window.OLYMPUS_DASHFX.wire(grid); } catch (e) { /* the panels stay flat glass */ } }
    }
    milestones(M);
    S.drawn++;
  }

  // the stage's scroll parallax (the floor and the orb move slower than the page): one passive listener, one rAF, only while the deck is on screen
  var parRaf = 0, onScreen = true;
  function par() { parRaf = 0; var r = box.getBoundingClientRect(); box.style.setProperty('--tdk-par', Math.max(-120, Math.min(120, -r.top * 0.25)).toFixed(1) + 'px'); }
  if (!still) {
    addEventListener('scroll', function () { if (onScreen && !parRaf) parRaf = requestAnimationFrame(par); }, { passive: true });
    if (window.IntersectionObserver) new IntersectionObserver(function (es) { onScreen = es[0].isIntersecting; }).observe(box);
  }

  // iPhone: the phone's tilt moves the panels only after the owner taps "Tilt 3D" (iOS asks for motion access on that tap). Other phones: no button.
  var tb = $('tdkTilt'), DOE = window.DeviceOrientationEvent;
  if (tb && !still && DOE && typeof DOE.requestPermission === 'function') {
    var asked = false; try { asked = localStorage.getItem('nq.tdk.tilt') === '1'; } catch (e) { /* private mode */ }
    tb.hidden = false; if (asked) tb.textContent = 'Tilt on';
    tb.addEventListener('click', function () {
      DOE.requestPermission().then(function (r) {
        tb.textContent = r === 'granted' ? 'Tilt on' : 'Tilt off';
        try { localStorage.setItem('nq.tdk.tilt', r === 'granted' ? '1' : '0'); } catch (e) { /* private mode */ }
      }).catch(function () { tb.textContent = 'Tilt off'; });
    });
  }

  // the kit's 3D layer: dashfx (glass / deep / tilt / depth), after the first paint
  function kit() {
    box.classList.add('fx');
    if (window.OLYMPUS_DASHFX) { window.OLYMPUS_DASHFX.wire(box); return; }
    var s = document.createElement('script'); s.src = '../olympus/dashfx.js?v=d2'; s.defer = true; document.body.appendChild(s);
  }
  // after the page's own late work (its idle-time cards): the kit never competes with the first screen's data or the cards below it
  function soon() { setTimeout(function () { if (window.requestIdleCallback) requestIdleCallback(kit, { timeout: 2500 }); else kit(); }, 1200); }
  if (document.readyState === 'complete') soon(); else addEventListener('load', soon, { once: true });

  addEventListener('nq:deck', function () { draw(window.NQ_DECK); });
  if (window.NQ_DECK) draw(window.NQ_DECK);
  window.TODAY_DECK = { draw: draw, state: function () { return { drawn: S.drawn, shown: S.shown, cards: box.querySelectorAll('.tdk-card').length }; } };
})();
