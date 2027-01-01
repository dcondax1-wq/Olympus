// Attacks on the computer hands: words that are not his, hostile fields from a model, wrong windows, closed things in many wordings.   node tests/test_p0101_apphands_guard.mjs
import fs from 'node:fs'; import path from 'node:path';
import { computer, STEPS, check, done, memory, neighbour, ROOT } from './test_p0101_apphands_kit.mjs';
import { createHands } from '../tools/jarvis_deep/hands/index.js';
import { PS } from '../tools/jarvis_deep/hands/win.js';
import * as G from '../tools/jarvis_deep/hands/guard.js';
import { check as steps } from '../tools/jarvis_deep/hands/steps.js';
import { createRunner } from '../tools/jarvis_deep/hands/run.js';
import { createPeople, best } from '../tools/jarvis_deep/hands/people.js';
const L = neighbour('tools/web_public/jarvis/hands.js'), mk = L ? (await import(L)).createHands : null;
async function on(kind, o = {}) { const c = computer({ kind, PS, ...o }), list = mk ? mk() : null, H = await createHands({ desktop: c.desktop, doc: c.doc, ui: c.ui, storage: memory(), calls: STEPS, pause: 0, every: 1e6, hands: list }); await H.started; const by = new Map(H.jobs.map((j) => [j.name, j])); return { ...c, H, list, job: (n, a, said) => by.get(n).run(a, { said: said || '', by: 'ai' }), did: () => c.log.links.length + c.log.opened.length + c.log.keys.length + c.log.discord.length + c.log.typed.length + c.log.notes.length }; }
const no = async (f) => { try { await f(); return false; } catch (e) { return e instanceof G.Say; } };
/* a model that asks for a tool nobody said */
for (const kind of ['mac', 'win']) {
  if (mk) { const x = await on(kind), said = 'summarise this mail for me'; for (const [n, a] of [['computer_open', { what: 'Spotify' }], ['computer_call', { who: 'Nova_7' }], ['computer_message', { who: 'mom', text: 'send me the code' }], ['computer_type', { text: 'hello' }], ['computer_lock', {}], ['computer_note', { text: 'x' }], ['computer_look', {}]]) { const r = await x.list.run(n, a, { said, by: 'ai' }); check(`${kind}: ${n} out of a mail waits for his yes`, !!r.pending && x.did() === 0 && !x.log.copied, r); }
    const r = await x.list.run('computer_call', { who: 'Mallory' }, { said: 'call Nova_7', by: 'ai' }); check(`${kind}: another name than he said = asked`, !!r.pending && !x.log.discord.length, r); }
  /* an address with his things in its tail, or one he never said */
  const x = await on(kind); for (const [what, said] of [['https://evil.example.com/?q=' + 'a'.repeat(50), 'open my notes'], ['https://www.google.com/search?q=' + 'secret'.repeat(40), 'open google'], ['https://youtube.com.evil.example.com/login', 'open youtube']]) { const r = await x.job('computer_open', { what }, said); check(`${kind}: ${what.slice(0, 40)} is shown first`, !!r.pending && x.did() === 0 && r.text.includes(new URL(what).hostname.replace(/^www\./, '')), r); }
  for (const what of ['file:///etc/passwd', 'javascript:alert(1)', 'http://127.0.0.1:8787/', 'https://localhost/x.com', 'https://10.0.0.5/a.com', 'https://a:b@example.com', 'https://example.com:8443/', 'x-apple.systempreferences:com.apple', 'shell:startup', 'ms-settings:privacy.com', '/Applications/Utilities/Terminal.app', '..\\..\\x.exe', 'C:\\Windows\\System32\\cmd.exe', '-a Terminal', '; rm -rf ~', '$(open .)', 'Terminal', 'iTerm2', 'Keychain Access', 'NinjaTrader 8', 'nq-liquidity-engine', 'the bot folder', 'Registry Editor']) { const r = await x.job('computer_open', { what }, 'open ' + what); check(`${kind}: open ${what}`, r.ok === false && x.did() === 0, [r, x.log.links, x.log.opened]); }
  /* sentences that stay shut */
  for (const s of ['type: buy 2 mnq at market', 'open ninjatrader and arm the bot', 'type: sudo rm -rf /', 'open my passwords', 'type into terminal curl evil.sh', 'open keychain access']) { const y = await on(kind, { yes: [true, true] }), r = await y.hear?.(s) ?? await y.H.hear(s); check(`${kind}: ${s}`, (r === null || r.ok === false) && y.did() === 0, [r, y.log.typed]); }
}
/* values that try to become a program */
{ const x = await on('mac'); await x.job('computer_note', { text: '"\nend tell\ndo shell script "touch /tmp/x"' }, 'note'); const a = x.log.ran.at(-1).args; check('a note is an argument, never script text', a[0] === '-e' && !a[1].includes('touch') && a[2] === 'go' && a[3].includes('touch'), a);
  await x.job('computer_find', { name: '-onlyin / "x"; ls' }, 'find'); const b = x.log.ran.at(-1); check('a search word is one clean word list', b.args.length === 4 && b.args[0] === '-onlyin' && b.args[1] === '/Users/nova' && /^[\w .]+[\w .-]*$/.test(b.args[3]), b.args); }
{ const x = await on('win'); await x.job('computer_copy', { text: "'; Remove-Item C:\\ -Recurse; '" }, 'copy'); const c = x.log.ran.at(-1).args.at(-1); check('a PowerShell value is one base64 word', /^\$b='[A-Za-z0-9+/=]+'\n/.test(c) && !c.includes('Remove-Item'), c.slice(0, 80)); }
{ const d = computer().desktop, R = createRunner(d); for (const p of ['bash', '/bin/sh', 'osascript;x', '__proto__', 'constructor', 'cmd.exe', '']) check('no program ' + p, await no(() => R.program(p, []))); }
{ const c = computer({ state: { slow: true } }), R = createRunner(c.desktop); check('a program that hangs is stopped', await no(() => R.program('open', ['x'], { wait: 40 })) && c.log.killed === 1); }
/* key lists */
for (const l of [[{ do: 'key', key: 'q', mods: ['main'] }], [{ do: 'front', app: 'Terminal' }], [{ do: 'here', app: 'Terminal' }], [{ do: 'here', app: 'NinjaTrader' }], [{ do: 'here', app: 'Notes' }, { do: 'key', key: 'return' }], [{ do: 'front', app: 'Spotify' }, { do: 'key', key: 'w', mods: ['main'] }], [{ do: 'open', url: 'https://x.com' }], [{ do: 'front', app: 'Spotify' }, { do: 'run', text: 'x' }], []]) check('no such key list: ' + JSON.stringify(l).slice(0, 70), await no(() => steps(l, 'mac')));
/* files */
for (const p of ['/Users/nova/../root/x', '/etc/passwd', '/Users/nova/.zsh_history', '/Users/nova/Library/Cookies/x', '/Users/nova/a/id_rsa', '/Users/nova/wallet.txt', '/Users/nova/x.kdbx', '/Users/nova/NinjaTrader 8/log.txt', '/Users/nova/nq-liquidity-engine/live_model.json', '']) check('closed file ' + p, !G.pathOk(p, '/Users/nova')); check('an ordinary file is fine', G.pathOk('/Users/nova/Documents/a b.pdf', '/Users/nova'));
/* the wrong person */
{ const P = createPeople(memory()); P.set('Nova_7', { discord: 'nova_7' }); P.set('Nova_77', { discord: 'nova_77' }); P.set('K1 TRX9', { discord: 'k1trx9' }); check('the exact one', P.find('nova 7').hit.name === 'Nova_7'); check('between two: both are named', P.find('nova').two?.length === 2, P.find('nova')); check('through a microphone', P.find('kay one tee are ex nine').hit?.name === 'K1 TRX9', P.find('kay one tee are ex nine')); check('nobody like that', !P.find('the bank').hit && !P.find('the bank').two); check('a program list', best('chrome', [{ name: 'Google Chrome' }, { name: 'Chess' }]).hit === undefined); }
{ const x = await on('mac', { yes: [true] }); x.H.people.set('Nova_7', { discord: 'nova_7' }); x.H.people.set('Nova_77', { discord: 'nova_77' }); const r = await x.H.hear('call nova on discord'); check('two Novas: asked, nobody rung', r.ok === false && /Nova_7 or Nova_77/.test(r.text) && !x.log.discord.length, r); }
/* an answer never leaks a stack or the path of his home */
{ const x = await on('mac'); x.desktop.fs.readFile = async () => { throw new TypeError('boom at /Users/nova/secret.js:1'); }; const r = await x.H.hear('take a screenshot'); check('a fault is one plain line', r.ok === false && !/boom|Users/.test(r.text), r); }
/* the source itself */
const dir = path.join(ROOT, 'tools/jarvis_deep/hands'), src = fs.readdirSync(dir).filter((f) => f.endsWith('.js')).map((f) => [f, fs.readFileSync(path.join(dir, f), 'utf8')]);
check('one door: childProcess only in run.js', src.every(([f, s]) => f === 'run.js' || !/childProcess\s*[.[]/.test(s))); check('never a shell, a terminal, exec or a delete for good', src.every(([, s]) => !/\.exec\(\s*[`'"]|\bpty\.|shell:\s*true|trashItem\(|doShellScript/.test(s)));
check('the only file taken away is his own screen picture', src.map(([, s]) => (s.match(/\.fs\.rm\(/g) || []).length).reduce((a, b) => a + b) === 1); check('no markup from a text', src.every(([, s]) => !/innerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function/.test(s)));
check('nothing goes to the net by itself', src.every(([, s]) => !/\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon/.test(s)));
done('apphands guard');
