// node rigrun.cjs key|nokey file out [wide]
const { rig, KEYS } = require(require('path').resolve(__dirname, '../../../../../tests/p0101_brain_rig.cjs')), fs = require('fs');
const [mode, file, out, kind] = process.argv.slice(2), L = fs.readFileSync(file, 'utf8').split('\n').map((l) => l.trim()).filter(Boolean);
(async () => {
  const o = []; const put = (x) => { o.push(x); fs.appendFileSync(out, x + '\n'); }; fs.writeFileSync(out, '');
  const keys = mode === 'key' ? { groq: KEYS.groq } : mode === 'both' ? { gemini: 'AIzaPRETEND000000000000000000000000000', groq: KEYS.groq } : null;
  const R = await rig({ keys, phone: kind !== 'wide', limit: 20000, think: (a) => ({ text: `(AI ${a.provider} ${a.model}) Answer about: ${a.question.slice(0, 70)}. First point here. Second point here.`, first: 200 }) });
  put('open at ' + new Date().toISOString());
  for (const t of L) {
    if (t === '--') { await R.p.evaluate(() => window.JARVIS_SMART.newTalk()); put('--- new talk'); continue; }
    if (keys) await R.p.evaluate(() => window.JARVIS_SMART.agent && window.JARVIS_SMART.agent.fresh());
    const r = await R.say(t); put(`\n> ${t}\n  [${r.intent}|${r.src}|${r.team || ''}|did ${r.did || ''}|as ${r.asked0 || ''}] ${r.ms}ms ${r.private ? 'PRIVATE' : ''} ${r.pending ? 'PENDING' : ''}\n  ${String(r.text).replace(/\n/g, ' / ').slice(0, 420)}`);
    for (const a of r.asked) { const sys = a.system || '', msgs = a.messages.filter((m) => m.role !== 'system').map((m) => JSON.stringify(m.content || m.parts)).join(' ## '); put(`   AI-> ${a.provider} ${a.model} effort=${a.body.reasoning_effort || JSON.stringify((a.body.generationConfig || {}).thinkingConfig || '')} max=${a.body.max_completion_tokens || (a.body.generationConfig || {}).maxOutputTokens || a.body.max_tokens} sys=${sys.length}ch tools=${a.tools.join(',')}\n      talk: ${msgs.slice(0, 1400)}`); }
  }
  put('errors ' + R.errs.slice(0, 3).join(' | ')); put('away ' + [...new Set(R.away.map((x) => x.url.split('/')[2]))].join(' ')); await R.close();
})().catch((e) => { console.log('crash', e); process.exit(1); });
