// MARKET BRAIN page (brain-page 2026-12-02; brain-live: + the grade card): renders window.MarketCore.view(index, hubs). textContent only; GETs of nq/hubs/*.json only.
(function () {
  'use strict';
  var M = window.MarketCore;
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function $(id) { return document.getElementById(id); }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }

  function getJson(name) {
    return fetch(new URL('hubs/' + name + '.json', location.href).href, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .catch(function () { return null; });
  }

  var DAY = window.MarketDay ? window.MarketDay.now(Date.now() / 1000) : { open: true, opens: '' };

  function badge(sc) {
    var b = el('span', 'score ' + sc.tone, sc.ok ? sc.text : 'no track record yet');
    b.title = sc.verdict; return b;
  }

  // one row per hub (t-dataroom 2026-12-25): name, score and what it says; tap for the rest
  function hubCard(c) {
    var a = el('article', 'hub ' + c.state); a.setAttribute('data-hub', c.id); a.setAttribute('data-state', c.state);
    var f = el('details', 'hf'), s = el('summary', 'hs');
    var h = el('div', 'hh'); h.appendChild(el('h3', null, c.title));
    if (c.state === 'missing') h.appendChild(el('span', 'soon', 'coming soon'));
    else h.appendChild(badge(c.score));
    s.appendChild(h);
    s.appendChild(el('p', 'hl', c.headline));
    if (c.state === 'stale') s.appendChild(el('p', 'stale', 'Old: last update ' + c.ageText + (c.asofText ? ' (' + c.asofText + ')' : '')));
    f.appendChild(s); a.appendChild(f);
    if (c.today.length) {
      var ul = el('ul', 'today');
      c.today.forEach(function (x) {
        var li = el('li'); var top = el('div', 'kv'); top.appendChild(el('span', 'k', x.k)); top.appendChild(el('b', 'v', x.v)); li.appendChild(top);
        if (x.why) li.appendChild(el('p', 'w', x.why));
        ul.appendChild(li);
      });
      f.appendChild(ul);
    }
    if (c.stats.length || c.method) {
      var d = el('details', 'more'); d.appendChild(el('summary', null, 'Numbers behind it'));
      c.stats.forEach(function (s) { var p = el('p', 'st'); p.appendChild(el('span', null, s.k + ': ')); p.appendChild(el('b', null, s.v)); if (s.nText) p.appendChild(el('span', 'n', ' (' + s.nText + ')')); d.appendChild(p); });
      if (c.score.what) d.appendChild(el('p', 'st', 'Scored on: ' + c.score.what));
      if (c.method) d.appendChild(el('p', 'st', 'How: ' + c.method));
      f.appendChild(d);
    }
    return a;
  }

  function row(l) {
    var r = el('div', 'lv ' + l.cls + (l.stale ? ' old' : '')); r.setAttribute('role', 'listitem');
    r.setAttribute('aria-label', l.name + ' at ' + l.priceText + (l.distText ? ', ' + l.distText : '') + (l.pText ? ', chance ' + l.pText : '') + ', from ' + l.hubName);
    r.appendChild(el('span', 'lp', l.priceText));
    var mid = el('span', 'lm'); mid.appendChild(el('b', null, l.name)); mid.appendChild(el('span', null, l.hubName + (l.distText ? ' · ' + l.distText : ''))); r.appendChild(mid);
    var t = el('span', 'lt'), bar = el('i'); bar.style.width = l.p == null ? '0%' : Math.round(l.p * 100) + '%'; t.appendChild(bar); r.appendChild(t);
    r.appendChild(el('span', 'lc', l.pText || '-'));
    return r;
  }

  function far(r, on) { if (on) r.classList.add('far'); return r; }

  function render(v) {
    // polish 2026-12-10: an as-of stamp on the headline itself (it used to live only in the footer): newest hub time, red when no hub is fresh
    var st = $('stamp'), newest = null, fresh = 0;
    v.cards.forEach(function (c) { if (c.raw && c.age != null && (newest == null || c.age < newest.age)) newest = c; if (c.raw && !c.stale) fresh++; });
    if (newest) { st.textContent = (fresh ? 'Updated ' : 'Last read ') + newest.asofText + ' (' + newest.ageText + ') \u00b7 ' + (fresh ? fresh + ' of ' + v.cards.length + ' parts are fresh' : 'every part waits for the next session'); st.className = 'stamp ' + (fresh && DAY.open ? 'ok' : 'old'); }
    else { st.textContent = 'No hub update yet: nothing below is a live read'; st.className = 'stamp old'; }
    // the market itself first: on a closed day the brain's words are its last read, never today's
    var dl = $('dayLine'); dl.hidden = DAY.open || !DAY.opens;
    if (!dl.hidden) dl.textContent = 'NQ is closed. It opens ' + DAY.opens + '.';
    document.body.setAttribute('data-market', DAY.open ? 'open' : 'closed');
    // closed: the news hub's "next big one" may already be over, so take the first other fresh hub's words
    var alt = !dl.hidden && /news/i.test(v.headFrom || '') ? v.cards.filter(function (c) { return c.raw && !c.stale && c.id !== 'news' && c.headline; })[0] : null;
    if (alt) { v.headline = alt.headline; v.headFrom = alt.title; }
    $('say').textContent = v.headline;
    var b = $('bias'); b.textContent = v.bias.text; b.className = 'chip bias ' + (v.bias.word || 'none');
    var r = $('range');
    if (v.range) { r.hidden = false; r.textContent = 'Range ' + v.range.text; } else r.hidden = true;
    $('biasWhy').textContent = v.bias.why ? 'Why: ' + v.bias.why + (v.range && v.range.why ? '. Range: ' + v.range.why + '.' : '.') : '';
    $('state').textContent = v.headFrom ? 'From: ' + v.headFrom : '';

    var hubs = $('hubs'); clear(hubs);
    v.cards.forEach(function (c) { hubs.appendChild(hubCard(c)); });

    var lad = $('ladder'); clear(lad);
    var L = v.levels;
    if (!L.ok) { lad.appendChild(el('p', 'none', v.have ? 'No levels in the hub files yet.' : 'Levels show up once the hubs report.')); }
    else {
      L.above.forEach(function (l, i) { lad.appendChild(far(row(l), i < L.above.length - 3)); });
      var now = el('div', 'now'); now.appendChild(el('span', null, L.price != null ? 'NQ ' + L.priceText : 'price not in the hubs')); lad.appendChild(now);
      L.below.forEach(function (l, i) { lad.appendChild(far(row(l), i > 2)); });
      $('lvAll').hidden = !lad.querySelector('.far');
      $('lvlSub').textContent = 'The ' + L.shown + ' nearest of ' + L.total + ' levels. The bar is the chance that price touches it in that session.';
    }

    $('sureSay').textContent = v.honest.say;
    var sl = $('surelist'); clear(sl);
    v.honest.rows.forEach(function (x) {
      var d = el('div', 'sr ' + (x.state === 'missing' ? 'missing' : x.score.tone)); d.setAttribute('data-hub', x.id);
      var top = el('div', 'srh'); top.appendChild(el('b', null, x.title));
      top.appendChild(el('span', 'srp', x.state === 'missing' ? 'coming soon' : x.score.ok ? Math.round(x.score.rate * 100) + '%' : '-'));
      d.appendChild(top);
      var tr = el('div', 'srt'); tr.setAttribute('role', 'img');
      tr.setAttribute('aria-label', x.title + ': ' + (x.score.ok ? x.score.text + ', baseline ' + Math.round(x.score.base * 100) + '%' : 'no track record'));
      var f = el('i', 'fill'); f.style.width = x.score.ok ? Math.round(x.score.rate * 100) + '%' : '0%'; tr.appendChild(f);
      var bl = el('i', 'base'); bl.style.left = Math.round(x.score.base * 100) + '%'; tr.appendChild(bl);
      d.appendChild(tr);
      d.appendChild(el('p', 'srv', x.state === 'missing' ? 'Not built yet.' : (x.score.ok ? x.score.text + '. ' : '') + x.score.verdict));
      sl.appendChild(d);
    });

    $('asof').textContent = v.have ? 'Built from ' + v.have + ' hub file' + (v.have === 1 ? '' : 's') + ' · ' + v.stateText + '.' : 'No hub files on the site yet: every hub says "coming soon".';
  }

  function load() {
    return getJson('index').then(function (ix) {
      var ids = ix && Array.isArray(ix.hubs) ? ix.hubs.filter(function (x) { return typeof x === 'string' && /^[a-z0-9_]{1,24}$/.test(x); }) : [];
      M.IDS.forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); });
      ids = ids.slice(0, 12);
      return Promise.all(ids.map(getJson)).then(function (list) {
        var hubs = {}; ids.forEach(function (id, i) { hubs[id] = list[i]; });
        render(M.view(ix, hubs, {}));
      });
    }).catch(function () { render(M.view(null, {}, {})); });
  }
  // brain-live 2026-12-02: the end-of-day grade card (hubs/today_grade.json from tools/hubs/grade_all.py), MarketCore.grade()
  function renderGrade(j) {
    var G = M.grade(j, {}), say = $('gradeSay'), list = $('gradeList'); if (!say || !list) return;
    say.textContent = G.text + (G.ok && G.stale ? ' (old: no newer grade yet)' : '');
    say.className = 'gsay ' + (G.ok ? G.tone : 'none');
    clear(list);
    G.rows.forEach(function (r) {
      var d = el('details', 'grow'); d.setAttribute('data-hub', r.id);
      var s = el('summary'); s.appendChild(el('b', null, r.title)); s.appendChild(el('span', 'gnum', r.calls ? r.right + ' of ' + r.calls : 'not counted')); d.appendChild(s);
      if (r.note) d.appendChild(el('p', 'gn', r.note));
      r.items.forEach(function (x) {
        var p = el('p', 'gi ' + (x.hit ? 'hit' : 'miss'));
        p.appendChild(el('span', 'gm', x.hit ? '✓' : '✗'));
        p.appendChild(el('span', null, x.name + ': called ' + x.call + ', got ' + x.got));
        d.appendChild(p);
      });
      list.appendChild(d);
    });
    $('gradeNote').textContent = G.ok ? (G.note || '') : '';
  }
  $('lvAll').addEventListener('click', function () {
    var on = $('ladder').classList.toggle('all'); this.setAttribute('aria-expanded', String(on)); this.textContent = on ? 'Show the nearest' : 'Show every level';
  });
  load();
  getJson('today_grade').then(renderGrade);
})();
