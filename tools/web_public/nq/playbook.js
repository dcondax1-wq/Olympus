// PLAYBOOK page (h7-playbook 2026-12-02): the one live line on top. The PC's report age (its own "t") and the ONE thing it asks for
// at the PC (ck.need, engine/pc_checklist.need), from the shared NQ feed. textContent only; GET only; never a made-up time.
(function () {
  'use strict';
  function ago(s) { s = Math.max(0, Math.floor(s)); return s < 60 ? 'just now' : s < 3600 ? Math.floor(s / 60) + ' min ago' : s < 86400 ? Math.floor(s / 3600) + ' h ago' : Math.floor(s / 86400) + ' days ago'; }
  function line(j) {
    var box = document.getElementById('now'), say = document.getElementById('nowSay'), meta = document.getElementById('nowMeta');
    if (!j || !(+j.t > 0)) { box.setAttribute('data-s', 'grey'); say.textContent = 'No report from the PC yet.'; meta.textContent = 'See card 8.'; return; }
    var age = Date.now() / 1000 - +j.t, need = j.ck && j.ck.need && j.ck.need.t ? String(j.ck.need.t).slice(0, 240) : '';
    meta.textContent = 'PC reported ' + ago(age) + '.';
    if (age > 2 * 3600) { box.setAttribute('data-s', 'old'); say.textContent = 'The PC has been quiet for a while: see cards 4 and 8.'; return; }
    if (need) { box.setAttribute('data-s', 'need'); say.textContent = 'Today the PC asks for one thing: ' + need; return; }
    box.setAttribute('data-s', 'ok'); say.textContent = 'Nothing needs you right now. The bot runs by itself.';
  }
  // a card named in the address opens (playbook.html#pb-stop)
  try { var h = location.hash && document.getElementById(location.hash.slice(1)); if (h && h.tagName === 'DETAILS') h.open = true; } catch (e) { /* none */ }
  var NQF = window.NQ_FEED;
  if (NQF) { var c = NQF.cached(); if (c) line(c); NQF.on(line); NQF.latest().then(function (j) { line(j); }, function () { line(null); }); }
  else if (window.PC_FEED) window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }).then(line, function () { line(null); });
  else line(null);
})();
