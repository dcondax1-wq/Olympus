// FOCUS (w26 p-focus): the timer from the clock, one record per session, the next task, score, streak and the sounds. node tests/test_w26_p-focus.mjs
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
process.env.TZ = 'America/New_York';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public', 'renaissance'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'focus-'));
const load = (f) => { const d = path.join(tmp, path.basename(f, '.js') + '.mjs'); fs.copyFileSync(path.join(R, f), d); return import(pathToFileURL(d)); };
const C = await load('plancore.js'), K = await load('plx/focus-core.js');
let bad = 0, n = 0; const T = (name, ok, info) => { n++; if (!ok) bad++; console.log((ok ? '[PASS] ' : '[FAIL] ') + name + (ok ? '' : '  -> ' + JSON.stringify(info))); };
const at = (s) => new Date(s).getTime(), t0 = at('2026-12-28T08:10:00'), M = 60000, day = '2026-12-28';

// the timer
let tm = K.newTimer({ mins: 25, task: 't1' }, t0);
T('a new timer survives plancore normState unchanged', JSON.stringify(C.normState({ timer: tm }).timer) === JSON.stringify(tm), C.normState({ timer: tm }).timer);
T('left comes from the clock, however long nobody looked', K.leftMs(tm, t0 + 10 * M) === 15 * M && K.leftMs(tm, t0 + 9e6) === 0 && K.clock(15 * M) === '15:00' && K.clock(90 * M) === '1:30:00' && K.clock(1) === '0:01');
T('a phone clock set back never shows more than the plan', K.leftMs(tm, t0 - 36e5) === 25 * M);
K.pause(tm, t0 + 10 * M); T('paused: frozen, never over', K.leftMs(tm, t0 + 9e7) === 15 * M && !K.isOver(tm, t0 + 9e7));
K.resume(tm, t0 + 60 * M); T('go on: the rest runs from now', tm.endsAt === t0 + 75 * M && tm.left === 0);
K.extend(tm, 5); T('+5 min moves the end and the plan; 180 is the most', tm.plan === 30 && tm.endsAt === t0 + 80 * M && !K.extend({ plan: 178, endsAt: 1, left: 0 }, 5));

// the record
const hist = [], s = C.normSession(K.toSession(tm, t0 + 5 * 36e5, { title: 'X' }));
T('ended while away: recorded at its real end, full time', s.full && s.mins === 30 && s.end === t0 + 80 * M && s.id === K.sessionId(tm), s);
T('recorded once (reload, second tab, the old page)', K.record(hist, s) && !K.record(hist, { ...s }) && !K.record(hist, { ...s, id: 'other' }) && hist.length === 1);
const e = K.toSession(K.newTimer({ mins: 50 }, t0), t0 + 20 * M);
T('stopped early keeps the minutes done', !e.full && e.mins === 20 && e.plan === 50, e);
T('under a minute and breaks are not sessions', K.toSession(K.newTimer({ mins: 25 }, t0), t0 + 40000) === null && K.toSession(K.newTimer({ mins: 5, phase: 'break' }, t0), t0 + 9e6) === null);
T('Analytics count it: focusWeek sees the session', C.focusWeek(hist, [], day).mins === 30);
T('5 to 180 minutes, whole', K.cleanMins('45') === 45 && !K.cleanMins(4) && !K.cleanMins(181) && !K.cleanMins('x'));

// what next
const tasks = C.normTasks([{ id: 'a', text: 'Call mom', due: day, time: '17:30' }, { id: 'b', text: 'Tiny', due: day, prio: 1, est: 5 }, { id: 'c', text: 'Proposal', due: day, prio: 1, est: 45 }, { id: 'd', text: 'Read', due: day }, { id: 'e', text: 'Blocked', due: day, prio: 1, deps: ['d'], top: day }]);
const st = C.normState({ events: [{ id: 'w', title: 'Work', cal: 'work', day, start: '09:00', end: '13:00' }], prefs: { pomo: 50 } });
const of = (m) => K.offer(C, st, tasks, day, m);
T('the next task: no clock time, not blocked, not tiny', of(840).task.id === 'c' && of(840).mins === 50, of(840));
T('only what fits before the next thing', of(515).mins === 25 && /Work/.test(of(515).why) && of(535) === null, [of(515), of(535)]);
T('nothing while something is on, nothing with no task', of(600) === null && K.offer(C, st, [], day, 840) === null);
tasks[3].block = { day, start: '14:00', end: '15:00' }; T('the task planned for now goes first', of(850).task.id === 'd');
T('a task with its own time later today is not pushed now; his one focus is', of(790).task.id === 'c' && (C.setDayFocus(st, day, 'Tiny'), of(790).task.id === 'c') && (tasks.push(C.normTask({ id: 'z', text: 'Write the page', due: day })), C.setDayFocus(st, day, 'write the page'), of(790).task.id === 'z'));
T('without a focus of his own it says what Today suggests', (C.setDayFocus(st, day, ''), K.nextTask(C, st, tasks, day, 790).id === C.suggestFocus(st, tasks.filter((t) => !t.time && !(t.est < 15)), day, '').task));

// score and streak
const mk = (d, plan, mins, full, o) => C.normSession({ start: t0 - d * 864e5, end: t0 - d * 864e5 + mins * M, plan, mins, full, outcome: o || '' });
const L4 = [mk(4, 25, 25, true), mk(3, 25, 10, false), mk(2, 50, 50, true), mk(1, 50, 20, false, 'done')];
T('no score under 5 sessions, and it says how many are missing', K.score(L4, t0 + 1).pct === null && K.score(L4, t0 + 1).need === 1);
const S5 = K.score([...L4, mk(0, 50, 25, false)], t0 + 1);   // 25 + 10 + 50 + 50 + 25 of 200
T('score = minutes done of minutes planned (task done early counts whole)', S5.did === 160 && S5.plan === 200 && S5.pct === 80 && S5.n === 5 && S5.finished === 3, S5);
T('older than 30 days and imported ones do not count', K.score([mk(31, 25, 25, true), { ...L4[0], imported: true }], t0).n === 0);
T('streak: one miss forgiven, two end it, today open breaks nothing', K.streak(C, [mk(1, 25, 25, true), mk(3, 25, 25, true), mk(6, 25, 25, true)], day).n === 2 && K.streak(C, [mk(1, 25, 25, true), mk(3, 25, 25, true)], day).forgiven === 1 && K.streak(C, [mk(3, 25, 25, true)], day).n === 0 && K.streak(C, [mk(2, 25, 25, true)], day).risk);
T('the break fits the work', K.breakFor(25, 5) === 5 && K.breakFor(50, 5) === 10 && K.breakFor(90, 5) === 20);

// the sounds
for (const [k] of K.SOUNDS.slice(1)) {
  const x = K.loop(k, 22050, 6); let pk = 0, e2 = 0, step = 0; for (let i = 0; i < x.length; i++) { pk = Math.max(pk, Math.abs(x[i])); e2 += x[i] * x[i]; if (i) step = Math.max(step, Math.abs(x[i] - x[i - 1])); }
  T(`sound ${k}: loud enough, never clips, the loop's seam is no bigger than its own steps`, pk <= .851 && Math.sqrt(e2 / x.length) > .02 && Math.abs(x[0] - x[x.length - 1]) <= step + .001, [pk, Math.sqrt(e2 / x.length), x[0] - x[x.length - 1], step]);
}
const g = K.grains(3000); T('the ring: every grain has its second, in order, inside the band', g.length === 12000 && g[4] > g[0] && Math.max(...g.filter((_, i) => i % 4 === 1)) <= 1);

// the files keep the house rules
const read = (f) => fs.readFileSync(path.join(R, 'plx', f), 'utf8'), js = read('focus.js') + read('focus-core.js') + read('focus-scene.js') + read('focus-sound.js'), css = read('focus.css');
T('no markup from data, no network, no storage of its own', !/innerHTML|insertAdjacentHTML|fetch\(|https?:\/\/(?!www\.w3\.org)|localStorage|sessionStorage/.test(js));
T('the line on Today never offers a start: only a running timer, a break or an open question', !/Start \$\{o\.mins\} min on/.test(read('focus.js')) && !/K\.offer/.test(read('focus.js').split('function line(el)')[1].split('\nfunction toggle')[0]));
T('no text under 13 px', !/font-size:\s*(?:[0-9]|1[0-2])px/.test(css));
console.log(`\n${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
