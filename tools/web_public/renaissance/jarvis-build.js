/* THE BUILD SCENE (2027-01-02): what JARVIS makes, built out of light in front of him. STUB of the first push: the interface is final, the picture comes with the next push.
 *   mountBuild(el, { gl, sound, from, still }) -> B        one file, no imports: the Claude-app page bundles it as it is
 *     el      the box the scene fills (position: relative / fixed). The scene lays its own layer over it, never takes a tap
 *     gl      false = the drawn version without WebGL            sound(name, pan)   'work' | 'part' | 'done' | 'open3d', pan -1..1
 *     from    () => ({ x, y, d }) in px inside el: where the core is; the parts come out of it. None = from the middle of the lower edge
 *   B.start({ title, kind, parts: [{ id, label }], page: [w, h] })   what is PLANNED: named outlines stand there. kind: site | app | deck | plan | trip | doc | mission ...
 *   B.part(id, { label, box })    this part is REALLY finished: it flies out as a glass plate and locks in. An unknown id is added. box = [x, y, w, h] in px of `page`
 *   B.step(text)                  one real step, in words
 *   B.done(rect | el) -> Promise<true | false>   the model turns square-on, lies down exactly in that rectangle (client px) and uncovers it; an element is hidden until then
 *   B.stop() -> Promise           it folds back into the core. B.on, B.rect(), B.destroy()
 * Never a timer, never an invented step: nothing moves forward unless somebody calls part(), step() or done(). */
export function mountBuild(el, o = {}) {
  const S = { on: false, title: '', kind: '', parts: [], steps: [] };
  return {
    start(d = {}) { S.on = true; S.title = d.title || ''; S.kind = d.kind || ''; S.parts = (d.parts || []).map((p) => ({ ...p, done: false })); S.steps = []; if (o.sound) o.sound('work', 0); return true; },
    part(id, d = {}) { let p = S.parts.find((x) => x.id === id); if (!p) { p = { id }; S.parts.push(p); } Object.assign(p, d, { done: true }); if (o.sound) o.sound('part', 0); return true; },
    step(t) { S.steps.push(String(t)); return true; }, async done() { S.on = false; if (o.sound) o.sound('done', 0); return true; }, async stop() { S.on = false; },
    rect: () => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; }, get on() { return S.on; }, get state() { return S; }, destroy() { S.on = false; },
  };
}
