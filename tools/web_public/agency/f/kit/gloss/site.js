// the slides and the thumb bar of a detailing draft
(function () {
  'use strict';
  document.querySelectorAll('[data-split]').forEach(function (b) { var r = b.querySelector('input'), set = function () { b.style.setProperty('--x', r.value + '%'); }; r.addEventListener('input', set); set(); });
  var bar = document.getElementById('thumb'), off = { hero: true, book: false }, io = new IntersectionObserver(function (es) { es.forEach(function (e) { off[e.target.id === 'book' ? 'book' : 'hero'] = e.isIntersecting; }); bar.classList.toggle('on', !off.hero && !off.book); }, { threshold: .08 });
  io.observe(document.querySelector('.hero')); io.observe(document.getElementById('book'));
})();
