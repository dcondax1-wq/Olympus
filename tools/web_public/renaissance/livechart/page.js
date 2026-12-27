/* The live chart's page: hands the desk its running day. nq/chartdata.js picks the source by itself: his PC over his private link, else the last recorded session of the site. */
(function () {
  'use strict';
  var back = document.getElementById('back'), from = '';
  try { from = document.referrer && new URL(document.referrer).origin === location.origin ? new URL(document.referrer).pathname : ''; } catch (e) { /* unknown */ }
  if (/\/renaissance\/(home|today)\.html$/.test(from)) { back.href = from.split('/').pop(); back.setAttribute('aria-label', 'Back to Home'); }
  function start(today) {
    if (!window.LIVE || !window.DESK) return;
    var way = {}, all = today && today.sessions || {};
    Object.keys(all).forEach(function (d) { if (all[d].way) way[d] = all[d].way; });
    window.NQ_TODAY = today || undefined;                      /* the day's news list, also when it is empty */
    window.NQ_USUAL = way;                                     /* the usual day for the Clock tool */
    var L = window.LIVE.create({ today: today, base: '../nq/' }), pc = false;
    try { pc = !!L.link(); } catch (e) { /* no link saved */ }
    window.DESK.more = [{ name: pc ? 'My PC' : 'Connect my PC', note: pc ? 'link settings' : 'live prices', go: function () { location.href = '../nq/pair.html'; } }];
    if (window.DESK.run) window.DESK.run(L); else L.data.subscribe(function (s) { window.DESK.feed(s); });
    L.start(); window.__live = L;
  }
  fetch('livechart/today.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(start);
})();
