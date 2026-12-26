/* One film as ONE file for a client site: the engine plus a single scene, no imports. Runs in the browser (the studio's "site file" button) and in
   node:  node tools/web_public/agency/kit/film/pack.js water > film-water.js */
export function pack(engine, sceneSrc, id) {
  if (!/^[a-z]+$/.test(id)) throw new Error('bad scene id');
  const scene = sceneSrc.replace(/^\s*\/\*[\s\S]*?\*\/\s*/, '').replace('export default', 'const ONE =');
  let e = engine.replace(/export const SCENES = \[[^\]]*\];/, `const SCENES = ['${id}'];`).replace(/export (async function|function|const)/g, '$1');
  e = e.replace(/import\(`\.\/scenes\/\$\{id\}\.js\?v=\w+`\)\.then\(m => m\.default\)/, 'Promise.resolve(ONE)').replace(/^\/\*[\s\S]*?\*\//, `/* Film hero: ${id}. Drawn live, no video, no tracking, no other files. */`);
  if (/\bimport\(|\bexport\b/.test(e.replace(/\/\*[\s\S]*?\*\//g, ''))) throw new Error('the engine changed: update pack.js');
  return `${e}\n${scene}\n`;
}
export function snippet(id, look, words, color) {
  const x = s => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return `<script type="module" src="film-${id}.js"></script>\n<film-hero scene="${id}" look="${look}"${color ? ` color="${x(color)}"` : ''} style="display:block;min-height:88svh;color:#fff;background:#0b0d10">\n  <div style="padding:clamp(24px,6vw,80px);max-width:42rem">\n    <h1>${x(words.head)}</h1>\n    <p>${x(words.line)}</p>\n  </div>\n</film-hero>`;
}
if (typeof process !== 'undefined' && process.argv && process.argv[1] && process.argv[1].endsWith('pack.js')) {
  const fs = await import('node:fs'), url = await import('node:url'), dir = url.fileURLToPath(new URL('.', import.meta.url)), id = process.argv[2] || '';
  process.stdout.write(pack(fs.readFileSync(dir + 'film.js', 'utf8'), fs.readFileSync(`${dir}scenes/${id}.js`, 'utf8'), id));
}
