/* tap a tooth, say how it feels, get a straight answer */
const TEETH = [["central incisor", 0.556, 0.125], ["lateral incisor", 0.653, 0.176], ["canine", 0.735, 0.244], ["first premolar", 0.799, 0.36], ["second premolar", 0.845, 0.478], ["first molar", 0.877, 0.635], ["second molar", 0.89, 0.832]];
const COMMON = { 'central incisor': 'front tooth', 'lateral incisor': 'second tooth from the middle', canine: 'eye tooth', 'first premolar': 'first small back tooth', 'second premolar': 'second small back tooth', 'first molar': 'first big back tooth', 'second molar': 'last big back tooth' };
const mouth = $('.mouth');
if (mouth) {
  const FEEL = {
    cold: { soon: 'Come in within two weeks', could: 'A zing that fades in seconds often means a worn spot or a small cavity. Small is the cheap time to fix it.', first: 'First visit: a look, one X-ray, a price. Often a small filling.' },
    bite: { soon: 'Come in this week', could: 'Sharp when you bite can be a crack or a filling that sits too high. Chew on the other side until we see it.', first: 'First visit: we find the exact spot. A high filling takes ten minutes to fix.' },
    throb: { soon: 'Call us today', could: 'Pain that throbs or wakes you can mean the nerve is involved. It rarely settles by itself.', first: 'First visit: we get you out of pain that day, then talk about the rest.' },
    chip: { soon: 'Call today, bring the piece', could: 'Keep the piece in milk. If there is no pain, it can wait a day or two.', first: 'First visit: many chips are rebuilt in one go, about 40 minutes.' },
    '': { soon: 'Tell us how it feels', could: 'Pick one of the four and we tell you how soon to come and what happens first.', first: 'This is a guide, not a diagnosis. We look before we say.' },
  };
  let jaw = 'top', tooth = null, feel = '';
  const box = $('.teeth'), sore = $('.sore');
  const label = (t) => `${jaw === 'top' ? 'Upper' : 'Lower'} ${t.side} ${COMMON[t.name]}`;
  const all = TEETH.flatMap(([name, x, y]) => [{ name, side: 'left', x, y }, { name, side: 'right', x: 1 - x, y }]).sort((a, b) => a.x - b.x);
  all.forEach((t) => { t.el = document.createElement('button'); t.el.type = 'button'; t.el.addEventListener('click', () => { tooth = tooth === t ? null : t; paint(); }); box.append(t.el); });
  const place = () => all.forEach((t) => { t.el.style.left = t.x * 100 + '%'; t.el.style.top = (jaw === 'top' ? t.y : 1 - t.y) * 100 + '%'; t.el.setAttribute('aria-label', label(t)); });
  function paint() {
    all.forEach((t) => t.el.setAttribute('aria-pressed', t === tooth));
    if (tooth) { sore.style.left = tooth.el.style.left; sore.style.top = tooth.el.style.top; }
    sore.classList.toggle('on', !!tooth);
    $('.which').textContent = tooth ? label(tooth) : 'No tooth picked yet';
    $('.feel-q').textContent = tooth ? 'How does it feel?' : 'Or just tell us how it feels';
    $('.tip').textContent = tooth ? 'Now say how it feels' : 'Tap the tooth';
    $$('.feels button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.feel === feel));
    const f = FEEL[feel]; $('.soon').textContent = f.soon; $('.could').textContent = f.could; $('.first').textContent = f.first;
    const go = $('.tell .btn'), urgent = feel === 'throb' || feel === 'chip';
    const line = $('.sheet a[href^="tel:"], footer a[href^="tel:"]');
    go.textContent = urgent ? 'Call ' + line.textContent.replace(/^Call\s*/, '').trim() : 'Book a visit'; go.href = urgent ? line.href : 'book.html' + location.search;
    const say = [tooth && label(tooth), feel && $(`[data-feel="${feel}"]`).textContent.toLowerCase()].filter(Boolean).join(': ');
    if (say) carry(say);
  }
  $$('.feels button').forEach((b) => b.addEventListener('click', () => { feel = feel === b.dataset.feel ? '' : b.dataset.feel; paint(); }));
  $$('.jaw button').forEach((b) => b.addEventListener('click', () => {
    if (jaw === b.dataset.jaw) return;
    jaw = b.dataset.jaw; tooth = null; $$('.jaw button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    mouth.classList.add('flip'); setTimeout(() => { mouth.dataset.jaw = jaw; $('img', mouth).alt = jaw === 'top' ? 'The row of upper teeth, seen from below' : 'The row of lower teeth, seen from above'; place(); paint(); mouth.classList.remove('flip'); }, 160);
  }));
  place(); paint();
}
const treats = $('#treats');
if (treats) {
  const T = [['First visit, exam and X-rays', '50 minutes. Nothing hurts.', 120], ['Cleaning', '30 minutes. Buzzing and cold water.', 95], ['White filling, one side', '40 minutes. Numb, then pressure.', 190], ['White filling, two sides', '50 minutes. Numb, then pressure.', 240], ['Crown', 'Two visits of an hour. Numb for the first.', 1150], ['Root canal, back tooth', '90 minutes. Numb. It ends the pain, not starts it.', 980], ['Tooth taken out', '30 minutes. Numb, then a firm push.', 210], ['Night guard', 'Two visits of 15 minutes. One scan.', 380], ['Whitening trays', 'One scan, then two weeks at home.', 290], ['Child under 12, check and clean', '25 minutes. They can sit on you.', 85]];
  const on = new Set();
  const money = (n) => '$' + n.toLocaleString('en-US');
  T.forEach(([n, d, p], i) => {
    const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-pressed', 'false');
    b.innerHTML = `<i aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M3 8.5l3.4 3.4L13 5"/></svg></i><b>${n}</b><em>${money(p)}</em><span>${d}</span>`;
    b.addEventListener('click', () => {
      on.has(i) ? on.delete(i) : on.add(i); b.setAttribute('aria-pressed', on.has(i));
      const L = [...on].sort((a, c) => a - c).map((k) => T[k]);
      $('.sum ul').innerHTML = L.map((x) => `<li><span>${x[0]}</span><span>${money(x[2])}</span></li>`).join('');
      $('.sum .none').hidden = L.length > 0; $('.tot b').textContent = money(L.reduce((s, x) => s + x[2], 0)); carry(L.map((x) => x[0]).join(', '));
    });
    treats.append(b);
  });
}
const hold = $('.hold');
if (hold) {
  const set = (v) => { hold.classList.toggle('on', v); $('.holdsay').textContent = v ? 'Stopped. Nothing moves until you let go.' : 'The clean is running.'; $('span', hold).textContent = v ? 'Stopped' : 'Hold to stop'; };
  hold.addEventListener('pointerdown', (e) => { hold.setPointerCapture(e.pointerId); set(true); });
  ['pointerup', 'pointercancel', 'blur'].forEach((n) => hold.addEventListener(n, () => set(false)));
  hold.addEventListener('keydown', (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); set(true); } }); hold.addEventListener('keyup', () => set(false));
  hold.addEventListener('contextmenu', (e) => e.preventDefault());
}
