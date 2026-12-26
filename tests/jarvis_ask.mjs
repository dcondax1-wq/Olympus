// Ask JARVIS from the command line, the way the phone does with no key: node tests/jarvis_ask.mjs "question" ... | --file questions.txt [--key] [--full]
import fs from 'node:fs';
const { newJarvis, net } = await import('./jarvis_world.mjs');
const a = process.argv.slice(2), full = a.includes('--full'), fi = a.indexOf('--file');
const qs = fi >= 0 ? fs.readFileSync(a[fi + 1], 'utf8').split('\n').map((x) => x.trim()).filter(Boolean) : a.filter((x) => !x.startsWith('--'));
net.ai = () => ({ text: 'AI says hi.' });
for (const q of qs) {
  const { J } = await newJarvis(a.includes('--key') ? { key: true } : {}); let r = null;
  for (const t of q.split('>>')) r = await J.ask(t.trim());
  console.log(`Q ${q}\n  [${r.src}/${r.intent}${r.private ? '/private' : ''}] ${r.text.replace(/\n/g, ' | ').slice(0, full ? 5000 : 420)}\n     from: ${r.from}`);
}
process.exit(0);
