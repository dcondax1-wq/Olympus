// the small parts of a plumber draft: old pipe / new pipe, "where is it wet", today in the week
const $ = s => document.querySelector(s)
const w = $('.pic input'); if (w) w.addEventListener('input', () => w.parentElement.style.setProperty('--x', w.value + '%'))
new IntersectionObserver(e => document.body.classList.toggle('past', !e[0].isIntersecting), { rootMargin: '-100px 0px 0px' }).observe($('.flood'))
const f = $('.where form')
if (f) { const tell = () => { f.querySelector('.out').textContent = f.querySelector('input:checked').dataset.say }; f.addEventListener('change', tell); f.addEventListener('submit', e => e.preventDefault()); tell() }
const d = document.querySelectorAll('.week li')[(new Date().getDay() + 6) % 7]; if (d) d.classList.add('now')
