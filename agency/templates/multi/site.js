/* The site's one script. Without it every page still works: it adds "Open now", marks today, fills in the form from a
   link, remembers light / dark and closes the menu. Nothing is fetched, nothing is tracked. */
(function () {
  'use strict';
  var d = document, D = null, DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  try { D = JSON.parse(d.getElementById('site-data').textContent); } catch (e) { D = null; }
  function each(sel, fn) { Array.prototype.forEach.call(d.querySelectorAll(sel), fn); }
  function clock(m) {
    m = m % 1440;
    if (m === 0) return 'midnight';
    if (m === 720) return 'noon';
    var h = Math.floor(m / 60), mm = m % 60;
    return (h % 12 || 12) + (mm ? ':' + (mm < 10 ? '0' : '') + mm : '') + (h < 12 ? ' AM' : ' PM');
  }
  function now(tz) {
    var t = new Date(), r = { day: (t.getDay() + 6) % 7, mins: t.getHours() * 60 + t.getMinutes() };
    if (!tz) return r;
    try {
      var m = {};
      new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(t).forEach(function (p) { m[p.type] = p.value; });
      if (DAYS.indexOf(m.weekday) >= 0) r = { day: DAYS.indexOf(m.weekday), mins: (parseInt(m.hour, 10) % 24) * 60 + parseInt(m.minute, 10) };
    } catch (e) { /* the visitor's own clock */ }
    return r;
  }
  function state(week, t) {
    var i, k, day, a = week[t.day] || [], y = week[(t.day + 6) % 7] || [];
    for (i = 0; i < y.length; i++) if (y[i][1] > 1440 && t.mins < y[i][1] - 1440) return { open: true, until: y[i][1] };
    for (i = 0; i < a.length; i++) if (t.mins >= a[i][0] && t.mins < a[i][1]) return { open: true, until: a[i][1], all: a[i][0] === 0 && a[i][1] >= 1440 };
    for (k = 0; k < 8; k++) {
      day = (t.day + k) % 7;
      for (i = 0; i < (week[day] || []).length; i++) if (k || week[day][i][0] > t.mins) return { open: false, day: k === 0 ? 'today' : k === 1 ? 'tomorrow' : DAYS[day], at: week[day][i][0] };
    }
    return { open: false };
  }
  if (D && D.week) {
    var t = now(D.tz), s = state(D.week, t);
    var text = s.open ? (s.all ? 'Open 24 hours today' : 'Open now, until ' + clock(s.until)) : s.day ? 'Closed now, opens ' + s.day + ' at ' + clock(s.at) : 'Closed now';
    each('[data-open]', function (e) { e.textContent = text; e.className = 'state ' + (s.open ? 'open' : 'closed'); });
    each('[data-days]', function (e) { if ((',' + e.getAttribute('data-days') + ',').indexOf(',' + t.day + ',') >= 0) e.classList.add('today'); });
    each('[data-hand]', function (e) { e.style.transform = 'rotate(' + t.mins / 4 + 'deg)'; e.classList.add('on'); });
  }
  var root = d.documentElement;
  each('[data-mode]', function (b) {
    b.addEventListener('click', function () {
      var m = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', m);
      try { localStorage.setItem('theme', m); } catch (e) { /* private window */ }
    });
  });
  var menu = d.querySelector('details.menu');
  if (menu) {
    menu.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('a')) menu.removeAttribute('open'); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu.open) { menu.removeAttribute('open'); menu.querySelector('summary').focus(); } });
    d.addEventListener('click', function (e) { if (menu.open && !menu.contains(e.target)) menu.removeAttribute('open'); });
  }
  var bar = d.querySelector('.callbar'), acts = d.querySelector('.hero .actions');
  if (bar && acts && 'IntersectionObserver' in window) {
    bar.classList.add('away');
    new IntersectionObserver(function (e) { bar.classList.toggle('away', e[e.length - 1].isIntersecting); }).observe(acts);
  }
  var form = d.querySelector('form[name=contact]'), msg = d.getElementById('formmsg');
  if (form) {
    var need = [];
    try { need = new URLSearchParams(location.search).getAll('need').slice(0, 12); } catch (e) { need = []; }
    if (need.length) {
      var sel = d.getElementById('f-need'), box = d.getElementById('f-msg');
      Array.prototype.forEach.call(sel.options, function (o, i) { if (o.text === need[0]) sel.selectedIndex = i; });
      if (need.length > 1) box.value = 'I need: ' + need.join(', ') + '.\n';
    }
    form.addEventListener('submit', function (e) {
      if (form.hasAttribute('data-preview')) {
        e.preventDefault();
        msg.textContent = 'This is a preview, so nothing was sent. On the live site this message goes to the business.';
      } else if (form.hasAttribute('data-mailto')) {
        e.preventDefault();
        var f = form.elements, body = f.message.value + '\n\n' + f.name.value + '\n' + f.phone.value + (f.email.value ? '\n' + f.email.value : '');
        location.href = 'mailto:' + form.getAttribute('data-mailto') + '?subject=' + encodeURIComponent('Website: ' + f.service.value) + '&body=' + encodeURIComponent(body);
        msg.textContent = 'Your email app opens with the message. Press send there.';
      }
    });
  }
})();
