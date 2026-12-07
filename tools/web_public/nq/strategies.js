// STRATEGIES HUB page (day-strathub 2026-12-02): renders window.STRATS.view(strategies.json, the PC post). textContent only; one GET of its
// own research file + the shared NQ feed (nqfeed.js, the PC's signed public post). Sends nothing.
(function () {
  'use strict';
  var S = window.STRATS, file = null, lite = null, gotFile = false, gotFeed = false;
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function $(id) { return document.getElementById(id); }
  function tile(label, val, sub, tone) {
    var d = el('div', 'tile'); d.appendChild(el('span', null, label));
    var b = el('b', tone || null, val); d.appendChild(b);
    if (sub) d.appendChild(el('small', null, sub));
    return d;
  }

  function card(c) {
    var a = el('article', 'strat'); a.setAttribute('data-id', c.id); a.setAttribute('data-mode', c.mode);
    var h = el('div', 'sh');
    var t = el('h3'); t.appendChild(document.createTextNode(c.name + ' ')); t.appendChild(el('small', null, c.alias)); h.appendChild(t);
    var chips = el('div', 'chips');
    chips.appendChild(el('span', 'mode ' + c.mode, c.modeText));
    chips.appendChild(el('span', 'state ' + c.state.cls, c.state.word));
    h.appendChild(chips); a.appendChild(h);
    a.appendChild(el('p', 'plain', c.plain));

    var g = el('div', 'grid');
    if (c.week) g.appendChild(tile('Live this week', c.week.text, c.week.sub, c.week.tone));
    else g.appendChild(tile('Live this week', 'no live money', c.mode === 'sim' ? 'Sim / paper only' : 'paper only'));
    if (c.month) g.appendChild(tile('Live this month', c.month.text, c.month.sub, c.month.tone));
    else g.appendChild(tile('Live this month', '-', ''));
    g.appendChild(tile('Backtest a month', c.btPm, '', c.btTone));
    g.appendChild(tile('Win rate', c.winRate, ''));
    g.appendChild(tile('Avg R', c.avgR, ''));
    g.appendChild(tile('Best hours', c.hours, ''));
    a.appendChild(g);

    if (c.facts.length) {
      var ul = el('ul', 'facts');
      c.facts.forEach(function (f) { var li = el('li', f.tone || null, f.text); li.setAttribute('data-k', f.k); ul.appendChild(li); });
      a.appendChild(ul);
    }
    if (c.regimes.length) {
      var rg = el('div', 'regs'); rg.appendChild(el('h4', null, 'By market type (backtest $ a month)'));
      c.regimes.forEach(function (r) {
        var row = el('div', 'reg'); row.setAttribute('data-tone', r.tone);
        var top = el('div', 'rh'); top.appendChild(el('span', 'rn', r.name)); top.appendChild(el('b', r.tone || null, r.pmText)); row.appendChild(top);
        var tr = el('div', 'track'), f = el('i', 'fill'); f.style.width = Math.round(r.fill * 100) + '%'; tr.appendChild(f); row.appendChild(tr);
        rg.appendChild(row);
      });
      a.appendChild(rg);
    }
    var lt = el('div', 'last'); lt.appendChild(el('h4', null, c.mode === 'live' ? 'Last 5 live trades' : 'Last paper trades'));
    if (!c.last.length) lt.appendChild(el('p', 'empty', c.mode === 'live' ? 'No live trade of this strategy in the PC post yet.' : 'No paper trades in the files yet.'));
    else {
      var ol = el('ol', 'trades');
      c.last.forEach(function (x) {
        var li = el('li', 'tr'); li.setAttribute('data-tone', x.tone);
        var l = el('span', 'tw'); l.appendChild(el('span', null, x.when)); if (x.acct) l.appendChild(el('small', null, x.acct)); li.appendChild(l);
        li.appendChild(el('b', x.tone || null, x.usd)); ol.appendChild(li);
      });
      lt.appendChild(ol);
    }
    a.appendChild(lt);
    var go = el('a', 'room', 'Open the ' + c.name + ' room'); go.href = c.room; a.appendChild(go);
    return a;
  }

  function render() {
    var v = S.view(file, lite, {});
    $('sampleTop').hidden = !v.sample; $('sampleBan').hidden = !v.sample;
    $('say').textContent = !(gotFile && gotFeed) ? 'Loading the strategies...' : v.live ? v.live.say : 'No report from the PC yet: live $ show once it posts.';
    var w = $('totWeek'), m = $('totMonth');
    w.textContent = v.live ? v.live.week.text : '-'; w.className = v.live ? v.live.week.tone : '';
    m.textContent = v.live ? v.live.month.text : '-'; m.className = v.live ? v.live.month.tone : '';
    $('totWeekN').textContent = v.live ? v.live.week.n + ' trade' + (v.live.week.n === 1 ? '' : 's') : '';
    $('totMonthN').textContent = v.live ? v.live.month.n + ' trade' + (v.live.month.n === 1 ? '' : 's') : '';
    $('unnamed').hidden = !v.unnamed; $('unnamed').textContent = v.unnamed;
    $('pc').textContent = gotFeed ? v.pcText : 'Waiting for the PC report...';
    $('pc').className = 'note' + (gotFeed && v.pcOld ? ' warn' : '');
    $('fileSay').hidden = !(gotFile && v.fileSay); $('fileSay').textContent = v.fileSay;
    var box = $('cards'); box.textContent = '';
    v.cards.forEach(function (c) { box.appendChild(card(c)); });
    $('asof').textContent = !gotFile ? 'Loading...' : v.sample ? 'Research numbers: waiting for data (placeholder file, not shown).' : v.ok ? 'Research as of ' + (v.asofText || 'an unknown time') + ' (' + v.ageText + ')' + (v.old ? ': old, a newer file is due.' : '.')
      : 'No research file yet (nq/strategies.json). Live $ and states still come from the PC.';
  }

  fetch('strategies.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (j) { file = j; }, function () { file = null; })
    .then(function () { gotFile = true; render(); });

  var NQF = window.NQ_FEED;   // the shared NQ feed: the kept post at once, then every newer post; else one PC_FEED read a minute
  function load() {
    if (NQF) { NQF.latest().then(function (j) { gotFeed = true; if (j) lite = j; render(); }, function () { gotFeed = true; render(); }); return; }
    if (!window.PC_FEED) { gotFeed = true; render(); return; }
    window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href })
      .then(function (j) { gotFeed = true; lite = j || lite; render(); }, function () { gotFeed = true; render(); });
  }
  render();
  if (NQF) { var first = NQF.cached(); if (first) { lite = first; render(); } NQF.on(function (j) { lite = j || lite; gotFeed = true; render(); }); }
  load(); if (!NQF) setInterval(load, 60000);
})();
