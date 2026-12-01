// READY BOARD page (day-readyboard 2026-12-01): renders window.READY.board(lite). textContent only; GET only (the shared NQ feed).
(function () {
  'use strict';
  var lite = null, got = false;
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function barEl(b) {
    var w = el('div', 'bar'); w.setAttribute('data-id', b.id); w.setAttribute('data-tone', b.tone);
    var hd = el('div', 'bh'); hd.appendChild(el('span', 'bl', b.label)); hd.appendChild(el('b', 'bv', b.text)); w.appendChild(hd);
    var tr = el('div', 'track'); tr.setAttribute('role', 'img'); tr.setAttribute('aria-label', b.label + ': ' + b.text + (b.mark ? ', ' + b.mark : ''));
    var fi = el('i', 'fill'); fi.style.width = Math.round(b.fill * 100) + '%'; tr.appendChild(fi);
    if (b.markAt != null) { var m = el('i', 'mark'); m.style.left = Math.round(b.markAt * 100) + '%'; tr.appendChild(m); }
    w.appendChild(tr);
    if (b.mark) w.appendChild(el('div', 'bm', b.mark));
    return w;
  }
  function todayLine(t) {
    if (!t) return 'Today: no trade reported.';
    if (t.words) return 'Today (' + t.where + '): ' + t.words + '.';
    var s = 'Today (' + t.where + '): ' + t.n + ' closed';
    if (t.usd != null) s += ', ' + window.READY.usd(t.usd, true);
    else if (t.R != null) s += ', ' + (t.R >= 0 ? '+' : '') + (Math.round(t.R * 10) / 10) + 'R';
    if (t.o) s += ', ' + t.o + ' open';
    if (t.sk) s += ', ' + t.sk + ' skipped';
    return s + '.';
  }
  function botCard(b) {
    var c = el('section', 'card bot'); c.setAttribute('data-id', b.id); c.setAttribute('data-status', b.status);
    var hd = el('div', 'row');
    var nm = el('div', 'nm'); nm.appendChild(el('h2', null, b.name)); nm.appendChild(el('span', 'what', b.what)); hd.appendChild(nm);
    hd.appendChild(el('span', 'st', b.statusWord)); c.appendChild(hd);
    var tiles = el('div', 'tiles');
    [[b.netNote ? 'Net · ' + b.netNote : 'Net', b.netText, 'net'], ['Trading days', String(b.days), 'days'], ['Trades', b.f + ' / ' + b.need, 'n']].forEach(function (x) {
      var t = el('div', 'tile'); t.setAttribute('data-k', x[2]); t.appendChild(el('span', null, x[0])); t.appendChild(el('b', null, x[1])); tiles.appendChild(t);
    });
    c.appendChild(tiles);
    b.bars.forEach(function (x) { c.appendChild(barEl(x)); });
    c.appendChild(el('p', 'today', todayLine(b.today)));
    c.appendChild(el('h3', null, b.status === 'yes' ? 'Next' : 'What is left'));
    var ul = el('ul', 'left'); b.left.forEach(function (s) { ul.appendChild(el('li', null, s)); }); c.appendChild(ul);
    if (!b.reported) c.classList.add('nr');
    return c;
  }
  function render() {
    var R = window.READY, r = R.board(lite);
    var hero = document.getElementById('hero');
    hero.setAttribute('data-ready', String(r.ready)); hero.setAttribute('data-old', r.old ? '1' : '0');
    document.getElementById('say').textContent = got || lite ? r.say : 'Loading the PC report...';
    document.getElementById('meta').textContent = r.age == null ? (got ? 'No PC report' : '') : 'PC reported ' + r.ageText + (r.old ? ' (old: numbers may have moved)' : '');
    var bots = document.getElementById('bots'); bots.textContent = '';
    r.bots.forEach(function (b) { bots.appendChild(botCard(b)); });
    var t = r.tpa;
    document.getElementById('tpaSay').textContent = t.say;
    document.getElementById('tpaRow').hidden = !(t.reported && t.c);
    document.getElementById('tpaHyp').textContent = t.reported ? t.hypText : '-';
    document.getElementById('tpaAct').textContent = t.reported ? t.actText : '-';
    document.getElementById('tpa').setAttribute('data-better', t.better || '');
  }
  var NQF = window.NQ_FEED;   // the shared NQ feed (nqfeed.js): kept post at once + every newer post; else the old 60 s read
  function load() {
    if (NQF) { NQF.latest().then(function (j) { got = true; if (j) lite = j; render(); }, function () { got = true; render(); }); return; }
    if (!window.PC_FEED) { got = true; render(); return; }
    window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href })
      .then(function (j) { got = true; lite = j || null; render(); }, function () { got = true; render(); });
  }
  render();
  if (NQF) { var first = NQF.cached(); if (first) { lite = first; render(); } NQF.on(function (j) { lite = j || lite; render(); }); }
  load(); if (!NQF) setInterval(load, 60000);
})();
