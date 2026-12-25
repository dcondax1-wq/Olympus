/* THE REAL TOTAL (team wave 12-25): the Ledger counts only the entries it holds (this phone + the site's account list); the money file
   (../money/truth.json, the Money center's source) counts every confirmed payout and purchase. This puts that total beside the Ledger's and
   says how many of its evals the Ledger has. Read only: neither number is changed. No file = just the link. */
(function () {
  'use strict';
  var D = document, SRC = D.currentScript && D.currentScript.src || location.href;
  var usd = function (v) { return (v < 0 ? '-$' : '$') + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  function start() {
    var link = D.getElementById('realTotal'), hero = D.getElementById('hero'), k = D.getElementById('heroK'); if (!link || !hero || !k) return;
    fetch(new URL('../money/truth.json', SRC).href, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(function (T) {
      if (!T || T.kind !== 'olympus-money-truth' || !T.net || typeof T.net.usd !== 'number') return;
      var all = ((T.spent && T.spent.items) || []).filter(function (x) { return /eval/i.test(x.what + ' ' + x.type); }).length;
      link.querySelector('b').textContent = usd(T.net.usd);
      link.querySelector('small').textContent = 'Money center' + (T.asof ? ', ' + String(T.asof).slice(0, 10) : '');
      var put = function () { var n = Number(hero.dataset.evals); k.textContent = hero.dataset.evals && all && n <= all ? 'Entries in this ledger: ' + n + ' of ' + all + ' evals' : 'Entries in this ledger'; };
      put(); new MutationObserver(put).observe(hero, { attributes: true, attributeFilter: ['data-evals'] });
    });
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
})();
