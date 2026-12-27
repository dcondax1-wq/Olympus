const $$ = s => [...document.querySelectorAll(s)], $ = s => document.querySelector(s)
$$('.ba input').forEach(i => i.addEventListener('input', () => i.parentElement.style.setProperty('--x', i.value + '%')))
const rule = $('.rule'), ans = $('.ans'), usd = n => '$' + n.toLocaleString('en-US')
const calc = () => { const a = +rule.age.value, f = +rule.fix.value, s = a * f, o = rule.querySelectorAll('output'); o[0].textContent = a + (a === 1 ? ' year' : ' years'); o[1].textContent = usd(f); ans.textContent = `${a} × ${usd(f)} is ${usd(s)}. ` + (s > 5000 ? "We'd price a new one next to the repair." : "We'd fix it.") }
rule.addEventListener('input', calc); rule.addEventListener('submit', e => e.preventDefault()); calc()
$('.mo').innerHTML = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ').map((m, i) => `<i class="${i === 3 || i === 9 ? 'v' : ''}">${innerWidth < 600 ? m[0] : m}</i>`).join('')
const days = $('.days'), now = new Date(), opts = ['Right now']
for (let i = 1; opts.length < 5; i++) { const d = new Date(now); d.setDate(now.getDate() + i); if (d.getDay()) opts.push(d.toLocaleDateString('en-US', { weekday: 'long' }) + (opts.length % 2 ? ' morning' : ' afternoon')) }
days.insertAdjacentHTML('beforeend', opts.map((o, i) => `<label><input type="radio" name="d" value="${o}"${i ? '' : ' checked'}><span>${o}</span></label>`).join(''))
const f = $('.book form'), say = () => { const d = f.d.value; f.querySelector('.done p').textContent = d === 'Right now' ? `Call and say "${f.w.value}". A person picks up, at any hour.` : `Call and say "${f.w.value}, ${d.toLowerCase().replace(/^./, c => c.toUpperCase())}". That's all we need to start.` }
f.addEventListener('change', say); f.addEventListener('submit', e => e.preventDefault()); say()
const near = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('on'); near.unobserve(e.target) } }), { rootMargin: '900px' }); $$('.mo,.book').forEach(x => near.observe(x))
new IntersectionObserver(e => document.body.classList.toggle('past', !e[0].isIntersecting), { rootMargin: '-120px 0px 0px' }).observe($('.hero'))
