(function () {
  'use strict';
  var $ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  // before / after: the range input is the handle, so it works with finger, mouse and keys
  $('[data-split]').forEach(function (b) {
    var r = b.querySelector('input[type=range]'), set = function () { b.style.setProperty('--x', r.value + '%'); };
    r.addEventListener('input', set); set();
    b.addEventListener('pointermove', function (e) { if (e.pointerType !== 'mouse' || e.buttons) return; var q = b.getBoundingClientRect(); r.value = (e.clientX - q.left) / q.width * 100; set(); });
  });
  var size = 0, names = ['coupe or sedan', 'SUV', 'truck or van'], money = function (n) { return '$' + Number(n).toLocaleString('en-US'); };
  var cost = {}; $('.menu li').forEach(function (li) { cost[li.querySelector('h3').textContent] = li.querySelector('.cost').dataset.p.split(',').map(Number); });
  var car = document.getElementById('b-car'), what = document.getElementById('b-what'), day = document.getElementById('b-day'), sum = document.getElementById('b-sum'), text = document.getElementById('b-text');
  function book() {
    var c = car.value.trim() || 'a ' + names[size]; sum.textContent = what.value + ' for a ' + names[size] + ' is ' + money(cost[what.value][size]) + '.';
    text.href = 'sms:+12405550142?&body=' + encodeURIComponent('Hi Low Sun, I drive ' + c + ' and I want ' + what.value + ' starting ' + day.value + '.');
  }
  $('input[name=size]').forEach(function (i) { i.addEventListener('change', function () { size = +i.value; $('.menu .cost').forEach(function (c) { c.textContent = money(c.dataset.p.split(',')[size]); }); book(); }); });
  $('[data-pick]').forEach(function (a) { a.addEventListener('click', function () { what.value = a.dataset.pick; book(); }); });
  [car, what, day].forEach(function (e) { e.addEventListener('input', book); }); book();
  // the thumb bar shows between the first screen and the booking
  var bar = document.getElementById('thumb'), off = { top: true, book: false };
  new IntersectionObserver(function (es) { es.forEach(function (e) { off[e.target.id] = e.isIntersecting; }); bar.classList.toggle('on', !off.top && !off.book); }, { threshold: .08 }).observe(document.getElementById('top'));
  var o2 = new IntersectionObserver(function (es) { off.book = es[0].isIntersecting; bar.classList.toggle('on', !off.top && !off.book); }, { threshold: .08 }); o2.observe(document.getElementById('book'));
})();
