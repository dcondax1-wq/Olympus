// DRAWS HUB page (day-dolhub 2026-12-01): renders window.DOL.view(dol_hub.json). textContent only; one GET of the page's own file.
(function () {
  'use strict';
  var D = window.DOL, hub = null, got = false, picked = null;
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function $(id) { return document.getElementById(id); }

  // ---------------------------------------------------------------- 1. the ladder
  function showPick(lad) {
    var box = $('pick'); box.textContent = '';
    var p = null;
    lad.pools.forEach(function (x) { if (x.i === picked) p = x; });
    if (!p) { box.className = 'pick empty'; box.appendChild(el('p', null, lad.pools.length ? 'Tap a pool for its type, price, distance and chance.' : '')); return; }
    box.className = 'pick';
    D.poolText(p).forEach(function (s) { box.appendChild(el('p', null, s)); });
    [].forEach.call($('ladder').querySelectorAll('.pool'), function (b) { b.setAttribute('aria-pressed', +b.getAttribute('data-i') === picked ? 'true' : 'false'); });
  }
  function drawLadder(v) {
    var lad = v.ladder, box = $('ladder'); box.textContent = '';
    $('say').textContent = got ? v.say : 'Loading the draw map...';
    $('lean').textContent = lad.ok && lad.leanSay ? lad.leanSay : '';
    box.hidden = !lad.ok;
    if (!lad.ok) { $('pick').textContent = ''; return; }
    box.style.height = lad.height + 'px';
    var now = el('div', 'nowline'); now.style.top = lad.mid + 'px';
    now.appendChild(el('span', 'nowtag', 'NQ ' + lad.priceText)); box.appendChild(now);
    lad.pools.forEach(function (p) {
      var b = el('button', 'pool ' + p.side + (p.clear ? ' clear' : '') + (p.dim ? ' dim' : '') + (p.star ? ' star' : ''));
      b.type = 'button'; b.setAttribute('role', 'listitem'); b.setAttribute('data-i', String(p.i)); b.setAttribute('aria-pressed', 'false');
      b.setAttribute('aria-label', p.typeText + ', ' + p.priceText + ', ' + p.distText + ', chance ' + p.probText + (p.clear ? ', clear path' : '') + (p.swept ? ', swept' : '') + (p.star ? ', most likely draw' : ''));
      b.style.top = (p.y - 22) + 'px';
      b.appendChild(el('span', 'pp', p.priceText));
      var t = el('span', 'pt'), bar = el('i', 'pb'); bar.style.width = Math.round(p.fill * 100) + '%'; bar.style.setProperty('--p', String(p.prob == null ? 0 : p.prob));
      t.appendChild(bar); b.appendChild(t);
      var l = el('span', 'pl'), top = el('b');
      if (p.star) top.appendChild(el('span', 'st', '★'));
      top.appendChild(document.createTextNode(p.probText === 'not scored' ? '-' : p.probText)); l.appendChild(top);
      l.appendChild(el('span', null, (p.side === 'buy' ? '▲ ' : '▼ ') + p.typeText));
      b.appendChild(l);
      b.addEventListener('click', function () { picked = p.i; showPick(lad); });
      box.appendChild(b);
    });
    if (picked == null && lad.star) picked = lad.star.i;
    showPick(lad);
  }

  // ---------------------------------------------------------------- 2. do draws work?
  function badge(pass) { return pass == null ? null : el('span', 'badge ' + (pass ? 'pass' : 'no'), pass ? 'PASS' : 'NO'); }
  function tile(label, val) { var d = el('div'); d.appendChild(el('span', null, label)); d.appendChild(el('b', null, val)); return d; }
  function botCard(r) {
    var c = el('article', 'bot'); c.setAttribute('data-bot', r.bot);
    c.setAttribute('data-call', r.known && r.wins === r.known && r.known >= 2 ? 'draw' : r.known ? 'live' : '');
    var h = el('div', 'bh'); h.appendChild(el('h3', null, r.name));
    if (r.best && r.best.badge) { var bg = badge(r.best.badge === 'PASS'); bg.textContent = '25K eval: ' + r.best.badge; h.appendChild(bg); }
    c.appendChild(h);
    var vs = el('p', 'vs');
    vs.appendChild(document.createTextNode('Live ')); vs.appendChild(el('b', null, r.livePmText));
    vs.appendChild(document.createTextNode(' · best draw exit ')); vs.appendChild(el('b', null, r.bestPmText));
    if (r.deltaText) { vs.appendChild(document.createTextNode(' ')); vs.appendChild(el('span', r.delta >= 0 ? 'up' : 'down', '(' + r.deltaText + ')')); }
    c.appendChild(vs);
    if (r.best) c.appendChild(el('p', 'note', 'Best draw exit: ' + r.best.name + '.'));
    var tb = el('table', 'per'), hr = el('tr');
    ['Period', 'Live', 'Draw exit', '25K'].forEach(function (s) { hr.appendChild(el('th', null, s)); });
    var th = el('thead'); th.appendChild(hr); tb.appendChild(th);
    var body = el('tbody');
    r.periods.forEach(function (p) {
      var tr = el('tr');
      tr.appendChild(el('td', null, p.label));
      tr.appendChild(el('td', p.better === 'live' ? 'win' : p.better ? 'lose' : null, p.liveText));
      tr.appendChild(el('td', p.better === 'draw' ? 'win' : p.better ? 'lose' : null, p.bestText));
      var td = el('td'), b = badge(p.pass); td.appendChild(b || document.createTextNode('-')); tr.appendChild(td);
      body.appendChild(tr);
    });
    tb.appendChild(body); c.appendChild(tb);
    c.appendChild(el('p', 'call', r.say));
    if (r.verdict) c.appendChild(el('p', 'note', 'Research note: ' + r.verdict));
    if (r.variants.length) {
      var dt = el('details', 'vars'); dt.appendChild(el('summary', null, 'All ' + r.variants.length + ' draw exit' + (r.variants.length === 1 ? '' : 's') + ' tested'));
      r.variants.forEach(function (x) {
        var w = el('div', 'var'), vh = el('div', 'vh');
        vh.appendChild(el('span', 'vn', x.name)); var b = x.badge ? badge(x.badge === 'PASS') : null; if (b) vh.appendChild(b); w.appendChild(vh);
        if (x.plain) w.appendChild(el('p', 'vp', x.plain));
        var g = el('div', 'vt');
        D.PERIODS.forEach(function (k) { g.appendChild(tile(k[1], x.pmText[k[0]])); });
        g.appendChild(tile('PF', x.pfText)); g.appendChild(tile('Max DD', x.ddText)); g.appendChild(tile('Trades', x.tpwText));
        w.appendChild(g);
        if (x.verdict) w.appendChild(el('p', 'note', x.verdict));
        dt.appendChild(w);
      });
      c.appendChild(dt);
    }
    return c;
  }
  function drawResults(v) {
    var box = $('bots'); box.textContent = '';
    if (!v.results.length) { box.appendChild(el('p', 'empty', got ? 'No exit results in the file yet.' : 'Loading...')); return; }
    v.results.forEach(function (r) { box.appendChild(botCard(r)); });
  }

  // ---------------------------------------------------------------- 3. what gets hit
  function drawStats(v) {
    var box = $('groups'); box.textContent = '';
    $('hitSub').textContent = 'How often price reached each kind of pool, and the average result of trading to it' + (v.stats.risk != null ? ' (in R and in $ at ' + D.usd(v.stats.risk) + ' risk).' : ' (in R).');
    v.stats.groups.forEach(function (g) {
      var c = el('div', 'grp'); c.setAttribute('data-g', g.id); c.appendChild(el('h3', null, g.title));
      if (!g.rows.length) c.appendChild(el('p', 'empty', got ? g.say : 'Loading...'));
      g.rows.forEach(function (r) {
        var s = el('div', 'sr'); s.setAttribute('data-tone', r.tone);
        var sh = el('div', 'sh'); sh.appendChild(el('span', 'sl', r.label)); sh.appendChild(el('span', 'sv', r.hitText + ' hit')); s.appendChild(sh);
        var tr = el('div', 'track'); tr.setAttribute('role', 'img'); tr.setAttribute('aria-label', r.label + ': hit ' + r.hitText + ', average ' + r.avgRText);
        var f = el('i', 'fill'); f.style.width = Math.round(r.fill * 100) + '%'; tr.appendChild(f); s.appendChild(tr);
        var sm = el('div', 'sm'), a = el('span');
        a.appendChild(document.createTextNode('avg ')); a.appendChild(el('b', null, r.avgRText)); if (r.usdText) a.appendChild(document.createTextNode(' · ' + r.usdText));
        sm.appendChild(a); sm.appendChild(el('span', null, r.nText)); s.appendChild(sm);
        c.appendChild(s);
      });
      box.appendChild(c);
    });
  }

  // ---------------------------------------------------------------- 4. footer + load
  function render() {
    var v = D.view(hub);
    drawLadder(v); drawResults(v); drawStats(v);
    $('sampleTop').hidden = !v.sample; $('sampleBan').hidden = !v.sample;
    var a = !got ? 'Loading...' : !v.ok ? 'No research file yet (dol_hub.json).' :
      'Research as of ' + (v.asofText || 'an unknown time') + ' (' + v.ageText + ')' + (v.old ? ': old, newer research may exist' : '') +
      (v.mapAsofText && v.mapAsofText !== v.asofText ? ' · pool map as of ' + v.mapAsofText : '') + '.';
    $('asof').textContent = a;
  }
  function load() {
    return fetch(new URL('dol_hub.json', location.href).href, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .then(function (j) { got = true; hub = j && typeof j === 'object' ? j : null; render(); }, function () { got = true; render(); });
  }
  render(); load();
  setInterval(load, 15 * 60000);
  window.addEventListener('nq:refresh', function (e) {   // nqnav's pull-to-refresh: re-read the file instead of reloading the page
    e.preventDefault(); var done = e.detail && e.detail.done; load().then(function () { if (done) done(); });
  });
})();
