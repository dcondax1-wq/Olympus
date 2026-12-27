(function () {
  'use strict';
  document.querySelectorAll('[data-split]').forEach(function (b) {
    var r = b.querySelector('input[type=range]'), set = function () { b.style.setProperty('--x', r.value + '%'); }; r.addEventListener('input', set); set();
  });
  // the ticket adds itself up
  var rows = Array.prototype.slice.call(document.querySelectorAll('.slip input')), sum = document.getElementById('sum'), said = document.getElementById('said');
  function add() { var t = 0, n = 0; rows.forEach(function (r) { if (r.checked) { t += +r.dataset.c; n++; } }); sum.textContent = '$' + t; said.textContent = n ? 'You said yes to ' + n + ' of ' + rows.length : 'You said no to all of it. That’s fine too.'; }
  rows.forEach(function (r) { r.addEventListener('change', add); }); add();
  // open or closed, on the shop's own clock
  try {
    var p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date()), g = function (k) { return p.filter(function (x) { return x.type === k; })[0].value; };
    var d = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(g('weekday')), m = +g('hour') * 60 + +g('minute'), H = [null, [450, 1050], [450, 1050], [450, 1050], [450, 1050], [450, 1050], [480, 720]], o = document.getElementById('open');
    var say = function (x) { var h = Math.floor(x / 60), q = x % 60; return (h % 12 || 12) + (q ? ':' + (q < 10 ? '0' : '') + q : '') + (h < 12 ? ' am' : h === 12 && !q ? ' noon' : ' pm'); };
    if (H[d] && m >= H[d][0] && m < H[d][1]) o.textContent = 'Open now, until ' + say(H[d][1]);
    else { var k = d, t = 0; if (!(H[d] && m < H[d][0])) { do { k = (k + 1) % 7; t++; } while (!H[k]); } o.textContent = 'Closed right now. Open ' + (t === 0 ? 'today' : t === 1 ? 'tomorrow' : 'Monday') + ' at ' + say(H[k][0]) + '.'; }
  } catch (e) { }
  var what = document.getElementById('b-what'), day = document.getElementById('b-day'), text = document.getElementById('b-text');
  function book() { text.href = 'sms:+13015550167?&body=' + encodeURIComponent('Hi, my ' + what.value + ' and I can drop it off ' + day.value + '.'); }
  what.addEventListener('input', book); day.addEventListener('input', book); book();
  var bar = document.getElementById('thumb'), off = { top: true, book: false }, io = new IntersectionObserver(function (es) { es.forEach(function (e) { off[e.target.id] = e.isIntersecting; }); bar.classList.toggle('on', !off.top && !off.book); }, { threshold: .08 });
  io.observe(document.getElementById('top')); io.observe(document.getElementById('book'));
})();
