/* Week in Review: the pure model (day-weekreview 2026-11-27). No DOM, no network: week.js draws what this returns; tests/test_nq_week.py runs it in node.
   Input = week_review.json (tools/week_review.py). Every function tolerates a missing / partial doc: an honest empty state, never a throw. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.WeekCore = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var num = function (v) { var x = Number(v); return (v === null || v === undefined || v === '' || !isFinite(x)) ? null : x; };

  function usd(v, sign) {
    var x = num(v);
    if (x === null) return '-';
    var s = '$' + Math.abs(Math.round(x)).toLocaleString('en-US');
    if (sign === false) return (x < 0 ? '-' : '') + s;
    return (x < 0 ? '-' : '+') + s;
  }
  function r(v) { var x = num(v); return x === null ? '' : (x >= 0 ? '+' : '') + x.toFixed(1) + 'R'; }
  function tone(v) { var x = num(v); return x === null || x === 0 ? 'flat' : x > 0 ? 'up' : 'dn'; }
  function plural(n, w, p) { return n + ' ' + (n === 1 ? w : (p || w + 's')); }

  function age(builtT, nowS) {
    var b = num(builtT);
    if (b === null) return { text: 'no build time', level: 'warn' };
    var s = Math.max(0, (num(nowS) === null ? Date.now() / 1000 : nowS) - b);
    var t = s < 90 ? 'just now' : s < 5400 ? Math.round(s / 60) + ' min ago' : s < 172800 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago';
    return { text: 'built ' + t, level: s < 6 * 3600 ? 'ok' : s < 36 * 3600 ? 'warn' : 'bad' };
  }

  function weeks(doc) { return (doc && Array.isArray(doc.weeks)) ? doc.weeks : []; }
  function pick(doc, key) {
    var ws = weeks(doc);
    if (!ws.length) return null;
    for (var i = 0; i < ws.length; i++) if (ws[i].key === key) return ws[i];
    for (var j = 0; j < ws.length; j++) if (ws[j].current) return ws[j];
    return ws[0];
  }
  // day-appqa: "This week" / "Last week" follow TODAY's New York date, not the file's build day (Mon 11-30 showed Nov 23-27 as "This week")
  function mondayOf(nowMs) {
    var d;
    try { d = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(nowMs)); } catch (e) { d = new Date(nowMs).toISOString().slice(0, 10); }
    var t = Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)), wd = new Date(t).getUTCDay();
    return new Date(t - ((wd + 6) % 7) * 864e5).toISOString().slice(0, 10);
  }
  function rel(w, nowMs) {
    if (!w || !/^\d{4}-\d{2}-\d{2}$/.test(String(w.key || ''))) return w && w.current ? 'this' : '';
    var m = mondayOf(nowMs === undefined ? Date.now() : nowMs), last = new Date(Date.parse(m + 'T00:00:00Z') - 7 * 864e5).toISOString().slice(0, 10);
    return w.key === m ? 'this' : w.key === last ? 'last' : '';
  }
  function pickerRows(doc, key, nowMs) {
    var cur = pick(doc, key);
    return weeks(doc).map(function (w, i) {
      var t = w.totals || {}, r = rel(w, nowMs);
      return { key: w.key, label: r === 'this' ? 'This week' : r === 'last' ? 'Last week' : w.label, sub: r === 'this' ? w.label : (r === 'last' ? w.label + ' · ' : '') + usd(t.usd), active: !!cur && cur.key === w.key, tone: tone(t.usd), grade: (w.grade || {}).letter || '' };
    });
  }

  function dayDots(w) {
    return ((w && w.days) || []).map(function (d) {
      var t = d.state === 'closed' ? 'closed' : d.state === 'future' ? 'future' : d.traded ? (num(d.usd) <= -5 ? 'loss' : num(d.usd) >= 5 ? 'win' : 'flat') : 'quiet';
      var glyph = t === 'closed' ? '🔒' : t === 'future' ? '·' : t === 'win' ? '🟢' : t === 'loss' ? '🔴' : t === 'flat' ? '🟡' : '⚪';
      return { dow: d.dow, d: d.d, tone: t, glyph: glyph, note: d.note || '', usd: d.traded ? usd(d.usd) : '' };
    });
  }

  function hero(w) {
    if (!w) return { empty: true, big: '$0', tone: 'flat', line: 'No week data yet. The page fills after the next build.', stats: [] };
    var t = w.totals || {};
    return {
      empty: false, big: t.n ? usd(t.usd) : '$0', tone: t.n ? tone(t.usd) : 'flat', line: w.headline || '',
      stats: [
        { k: 'Trades', v: String(t.n || 0), e: '🎯' },
        t.flat ? { k: 'Won / lost / BE', v: (t.wins || 0) + ' / ' + (t.losses || 0) + ' / ' + t.flat, e: '⚖️' } : { k: 'Won / lost', v: (t.wins || 0) + ' / ' + (t.losses || 0), e: '⚖️' },
        (num(t.be_saved) || 0) >= 1 ? { k: 'Break-even saved', v: usd(t.be_saved, false), e: '🛡️' } : null,
        { k: 'Setups skipped', v: String(t.setups_rejected || 0), e: '🚫' },
        { k: 'Backtest trades missed', v: String(t.missed || 0), e: (t.missed ? '⚠️' : '✅') }
      ].filter(Boolean),
      grade: w.grade || null
    };
  }

  function accountLine(a) {
    if (!a) return '';
    if (!a.n) return 'No trades this week.' + (a.note ? ' ' + a.note : '');
    return plural(a.n, 'trade') + ': ' + (a.wins || 0) + ' won, ' + (a.losses || 0) + ' lost' + (a.flat ? ', ' + a.flat + ' at break-even' : '') + '.';
  }
  function cardTitle(c) {
    var side = String(c.side || '').toUpperCase();
    return (side === 'LONG' ? '📈 ' : side === 'SHORT' ? '📉 ' : '') + (side || 'Trade') + (c.qty ? ' ×' + c.qty : '') + (c.setup ? ' · ' + c.setup : '');
  }
  function cardWhen(c) {
    var d = c.day ? c.day.slice(5).replace('-', '/') : '';
    return d + ((c.in_hm || c.out_hm) ? ' ' + (c.in_hm || '?') + (c.out_hm ? '→' + c.out_hm : '') + ' ET' : '');
  }
  function cardPrices(c) {
    var parts = [];
    if (num(c.entry) !== null) parts.push('in ' + Number(c.entry).toLocaleString('en-US', { maximumFractionDigits: 2 }));
    if (num(c.stop) !== null) parts.push('stop ' + Number(c.stop).toLocaleString('en-US', { maximumFractionDigits: 2 }));
    if (num(c.target) !== null) parts.push('target ' + Number(c.target).toLocaleString('en-US', { maximumFractionDigits: 2 }));
    return parts.join(' · ');
  }
  function cardTag(c) {
    if (c.mode === 'paper') return 'PAPER';
    if (c.phase === 'eval') return 'EVAL phase (before funding): not in the funded $';
    if (c.src === 'twin') return 'TWIN prices (the $ is the audited PC day)';
    return '';
  }

  var STATUS = { matched: { e: '✅', t: 'taken' }, missed: { e: '❌', t: 'missed' }, skipped: { e: '↪️', t: 'skipped by design' }, open: { e: '⏳', t: 'pending' }, extra: { e: '➕', t: 'extra' } };
  function twinStatus(s) { return STATUS[s] || { e: '•', t: String(s || '') }; }

  function rejectedEmpty(w) {
    var rj = (w && w.rejected) || {};
    if (rj.replay_n || (rj.live && rj.live.length)) return '';
    return 'No setups formed this week, or the twin file for it is not in the repo yet.';
  }
  function whyBar(rows) {
    var mx = 0;
    (rows || []).forEach(function (x) { mx = Math.max(mx, x.n || 0); });
    return (rows || []).map(function (x) { return { why: x.why, n: x.n, pct: mx ? Math.round(100 * x.n / mx) : 0, would: x.n_would ? (x.would >= 0 ? '+' : '') + x.would.toFixed(1) + 'R if taken (' + x.wins + ' of ' + x.n_would + ' would have won)' : '' }; });
  }

  function payoutPct(p) {
    if (!p) return null;
    var at = num(p.at) || 2100, pr = Math.max(0, num(p.profit) || 0);
    return Math.max(0, Math.min(100, Math.round(100 * pr / at)));
  }
  function clockRows(c) {
    return (c || []).map(function (k) {
      var left = num(k.left);
      return { name: k.name, last: k.last_fill, due: k.due, left: left, hard: k.hard, lvl: k.lvl, tone: k.lvl === 'ok' || !k.lvl ? 'ok' : (left !== null && left <= 1 ? 'bad' : 'warn'), text: left === null ? 'no clock data' : plural(left, 'day') + ' left (next fill by ' + (k.due || '?') + ')' };
    });
  }

  // t-accounts 12-25: the third Rapid ('rapid3') was never bought (owner 12-07), but tools/week_review.py still lists it, so its backtest
  // trades counted as missed. An unbought account that never traded is taken out here and the counts follow. No-op once the builder drops it.
  function real(doc) {
    ((doc && doc.weeks) || []).forEach(function (w) {
      var ghost = (w.accounts || []).some(function (a) { return a.id === 'rapid3' && !a.n && !(a.trades || []).length; });
      if (ghost) {
        var tw = (w.twin || []).filter(function (a) { return a.id === 'rapid3'; })[0], t = w.totals || {};
        w.accounts = w.accounts.filter(function (a) { return a.id !== 'rapid3'; });
        w.twin = (w.twin || []).filter(function (a) { return a.id !== 'rapid3'; });
        if (tw) {
          t.missed = Math.max(0, (t.missed || 0) - (tw.missed || 0)); t.twin_trades = Math.max(0, (t.twin_trades || 0) - (tw.expected || 0));
          ((w.grade && w.grade.rows) || []).forEach(function (r) {
            if (r.k !== 'Bot = backtest' || !/ taken$/.test(r.v)) return;
            r.v = (t.twin_trades - t.missed) + ' of ' + t.twin_trades + ' taken'; r.t = String(r.t).replace(/\d+ did not/, t.missed + ' did not');
          });
        }
      }
      var bots = (w.waiting && w.waiting.bots) || [];   // a stopped bot is not "all armed"
      if (w.current && bots.length && !bots.some(function (b) { return b.on; })) ((w.grade && w.grade.rows) || []).forEach(function (r) { if (/^all armed/.test(r.v)) r.v = 'bots off, clocks ok'; });
    });
    return doc;
  }

  function gradeView(g) {
    if (!g) return { empty: true, rows: [], letter: '-', emoji: '', say: 'No grade without a week.', note: '' };
    return { empty: false, letter: g.letter, emoji: g.emoji, say: g.say, rows: g.rows || [], note: g.note || '' };
  }

  return { rel: rel, mondayOf: mondayOf, usd: usd, r: r, tone: tone, plural: plural, age: age, pick: pick, pickerRows: pickerRows, dayDots: dayDots, hero: hero, accountLine: accountLine,
           cardTitle: cardTitle, cardWhen: cardWhen, cardPrices: cardPrices, cardTag: cardTag, twinStatus: twinStatus, rejectedEmpty: rejectedEmpty, whyBar: whyBar,
           payoutPct: payoutPct, clockRows: clockRows, real: real, gradeView: gradeView };
});
