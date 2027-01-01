// The PC from the phone and at the PC, with a pretend engine: node tests/test_n0101_pc_say.mjs
import { create } from '../tools/web_public/jarvis/extra/pc.js';
let good = 0, all = 0; const ok = (n, v) => { all++; if (v) good++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${n}`); };
function make({ phone = true, paired = true, run, tool = 'pc_find' } = {}) {
  const calls = []; let clock = 1e6;
  const OS = { phone, get: async () => ({ tool }), run: async (t, a) => { calls.push([t, a]); return run ? run(t, a) : { ok: true, say: 'Found roof.txt.', did: 'pc_find', items: [{ kind: 'file', title: 'roof.txt', path: 'C:\\x\\roof.txt', folder: 'Downloads' }] }; }, post: async (p, b) => { calls.push([p, b]); return { ok: true, say: b.yes ? '3 files moved.' : 'Left.' }; }, say: async () => ({ ok: true, say: 'I never delete anything for good.', did: 'pc_no' }) };
  return { T: create({ OS, remote: async () => ({ state: () => ({ paired }) }), now: () => clock }), calls, later: (ms) => { clock += ms; } };
}
let m = make(), r = await m.T.hear('find the roof file on my pc'); m.T.note('q', r);
ok('on the phone: found on the PC, private, with a picture', r.say === 'Found roof.txt.' && r.private === true && r.visual.kind === 'file' && r.visual.data.name === 'roof.txt' && r.visual.data.type === 'txt');
ok('and he goes on without naming it', (await m.T.hear('read it to me')) && m.calls.at(-1)[1].text === 'read it to me');
ok('not naming the PC on a phone is not mine', (await make().T.hear('find the roof file')) === null);
m.later(11 * 60e3); ok('after ten minutes "read it" is not mine any more', (await m.T.hear('read it')) === null);
m = make(); r = await m.T.hear('find it on my pc'); m.T.note('q', r); m.T.note('weather', { text: 'Sunny.', intent: 'weather' }); ok('another subject ends it', (await m.T.hear('read it')) === null);
ok('not paired: how to, one line, nothing sent', /Pair this phone once/.test((r = await (m = make({ paired: false })).T.hear('find x on my pc')).say) && !m.calls.length);
ok('the PC does not answer', /not answering/.test((await make({ run: () => ({ off: true }) }).T.hear('find x on my pc')).say));
ok('paired with the Mac', /paired with your Mac/.test((await make({ run: () => ({ ok: false, kind: 'not_ready', far: true, say: 'Your Windows PC does that.' }) }).T.hear('find x on my pc')).say));
ok('an older Olympus on the PC', /older than this page/.test((await make({ run: () => ({ ok: false, say: 'There is no tool called pc_say.' }) }).T.hear('find x on my pc')).say));
const ask = () => ({ ok: true, say: 'I can tidy 3 files. Move them?', did: 'pc_tidy', approval: 'a1' });
m = make({ run: ask, tool: 'pc_tidy' }); r = await m.T.hear('tidy my downloads on my pc'); m.T.note('q', r);
ok('a move asks first, nothing approved by itself', r.pending && !m.calls.some((c) => c[0] === 'approve'));
r = await m.T.hear('ok do it'); ok('his yes goes to that one question', r.say === '3 files moved.' && m.calls.at(-1)[1].id === 'a1' && m.calls.at(-1)[1].yes === true);
ok('a second yes does nothing', (await m.T.hear('yes')) === null || !m.calls.slice(0, -1).some((c, i, L) => c[0] === 'approve' && L.indexOf(c) !== i));
m.T.note('q', r); await m.T.hear('actually put it back'); ok('"actually put it back" goes to the PC', m.calls.at(-1)[0] === 'pc_say');
m = make({ run: ask, tool: 'pc_tidy' }); m.T.note('q', await m.T.hear('tidy my pc')); ok('no: nothing moves', /nothing moves/.test((await m.T.hear('nah')).say) && m.calls.at(-1)[1].yes === false);
m = make({ run: ask, tool: 'pc_tidy' }); m.T.note('q', await m.T.hear('tidy my pc')); m.T.note('w', { text: 'Sunny.', intent: 'weather' }); const before = m.calls.length; await m.T.hear('yes'); ok('a yes to another subject is never a yes to the PC', !m.calls.slice(before).some((c) => c[0] === 'approve'));
m = make({ run: ask, tool: 'pc_tidy' }); m.T.note('q', await m.T.hear('tidy my pc')); m.later(11 * 60e3); await m.T.hear('yes'); ok('an old question takes no yes', !m.calls.some((c) => c[0] === 'approve'));
m = make(); m.T.note('ideas', { text: 'Three ideas.\nOne, two, three.', intent: 'ideas' }); await m.T.hear('save that to my pc as a pdf called ideas'); ok('"save that to my pc as a pdf called ideas" makes the file from the last answer', m.calls[0][0] === 'pc_make' && m.calls[0][1].kind === 'pdf' && m.calls[0][1].name === 'ideas' && /One, two/.test(m.calls[0][1].text));
ok('nothing to save yet', /no answer of mine/.test((await make().T.hear('save that to my pc')).say));
r = await (m = make({ tool: 'pc_no', paired: false })).T.hear('delete everything on my pc'); ok('what he never does needs no PC and sends nothing there', /never delete/.test(r.say) && !m.calls.length);
ok('waking the PC is another team\'s', (await make({ tool: 'pc_wake' }).T.hear('wake my pc')) === null);
ok('at the PC he need not name it', (await make({ phone: false }).T.hear('find the roof file')).say === 'Found roof.txt.');
r = await make({ run: () => ({ ok: true, say: 'Fine.', did: 'pc_health', facts: { used: 61 } }) }).T.hear('how is my pc'); ok('how the PC is, as a gauge', r.visual.kind === 'gauge' && r.visual.data.value === 61);
console.log(`${good}/${all}`); process.exit(good === all ? 0 : 1);
