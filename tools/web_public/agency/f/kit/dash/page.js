// the small parts of a car repair draft: the brake slide, the ticket that counts, the noise finder, the call button
(function () {
  'use strict';
  var all = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }, one = function (s) { return document.querySelector(s); };
  all('.cmp input').forEach(function (i) { i.addEventListener('input', function () { i.parentElement.style.setProperty('--x', i.value + '%'); }); });
  var rows = all('.slip input'), said = one('.slip .sum'); function add() { var n = rows.filter(function (r) { return r.checked; }).length; said.textContent = n ? 'You said yes to ' + n + ' of ' + rows.length + '.' : 'You said no to all of it. That is fine too.'; }
  if (said) { rows.forEach(function (r) { r.addEventListener('change', add); }); add(); }
  var out = one('.noise .out'); all('.noise input').forEach(function (i) { var go = function () { if (i.checked) out.textContent = i.dataset.say; }; i.addEventListener('change', go); go(); });
  var off = { top: true, call: false }, io = new IntersectionObserver(function (es) { es.forEach(function (e) { off[e.target.id] = e.isIntersecting; }); document.body.classList.toggle('past', !off.top && !off.call); }, { threshold: .06 }); io.observe(one('#top')); if (one('#call')) io.observe(one('#call'));
})();
