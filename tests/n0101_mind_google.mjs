// A PRETEND GOOGLE for streamGenerateContent, as strict as the real one (aistudio.google.com/docs: generate-content, api-errors, api-key, google-search, thinking, function-calling; read 2026-12-31).
// A field it does not know, a model that is not there, a thinking level the model lacks, a lost thought signature, a search on a model without a free one: refused with Google's own status and body.
//   const G = new GoogleAI({ key: 'good'|'waking'|<a name in BAD>, wakes: 2, old25: false, limits: { model: 'day'|'minute'|'zero'|503 }, turn: (q) -> 'text' | { text, calls: [{ name, args }] } | { status, body } })
//   G.handle(url, headers, bodyText) -> { status, body, type }      G.fetch = the same as window.fetch      G.log = [{ model, body, search }]
const err = (code, status, message, details) => ({ status: code, type: 'application/json', body: JSON.stringify({ error: { code, message, status, ...(details ? { details } : {}) } }) });
const info = (reason, metadata) => [{ '@type': 'type.googleapis.com/google.rpc.ErrorInfo', reason, domain: 'googleapis.com', metadata: { service: 'generativelanguage.googleapis.com', ...(metadata || {}) } }];
/** what Google answers to a key it does not take: the real words, with a made-up project */
export const BAD = {
  bad: () => err(400, 'INVALID_ARGUMENT', 'API key not valid. Please pass a valid API key.', info('API_KEY_INVALID')),
  expired: () => err(400, 'INVALID_ARGUMENT', 'API key expired. Please renew the API key.', info('API_KEY_INVALID')),
  leaked: () => err(403, 'PERMISSION_DENIED', 'Your API key was reported as leaked. Please use another API key.'),
  open: () => err(403, 'PERMISSION_DENIED', 'Requests from unrestricted API keys are no longer accepted. Create a new key.'),
  limited: () => err(403, 'PERMISSION_DENIED', 'Requests from referer https://example.github.io/ are blocked.', info('API_KEY_HTTP_REFERRER_BLOCKED')),
  off: () => err(403, 'PERMISSION_DENIED', 'Generative Language API has not been used in project 123456789012 before or it is disabled.', info('SERVICE_DISABLED')),
  denied: () => err(403, 'PERMISSION_DENIED', 'Your project has been denied access. Please contact support.'),
  verify: () => err(403, 'PERMISSION_DENIED', 'Project 123456789012 must be verified before it can use the Gemini API Free tier. Verify the project at https://aistudio.google.com/verify?project=123456789012', info('FREE_TIER_VERIFICATION_REQUIRED')),
  place: () => err(400, 'FAILED_PRECONDITION', 'Gemini API free tier is not available in your country. Please enable billing on your project in Google AI Studio.'),
  place2: () => err(400, 'FAILED_PRECONDITION', 'User location is not supported for the API use.'),
  nofree: () => err(403, 'PERMISSION_DENIED', 'The free tier is not available for this project.'),
  credit: () => err(402, 'RESOURCE_EXHAUSTED', 'Your Prepay credit balance is depleted.'),
  closed: () => err(403, 'PERMISSION_DENIED', 'The caller does not have permission'),
  waking: () => err(401, 'UNAUTHENTICATED', 'API key not valid. Please pass a valid API key.', info('ACCESS_TOKEN_TYPE_UNSUPPORTED')),
};
const LEVELS = { 'gemini-helium': 'minimal low medium high xhigh', 'gemini-4-hydrogen': 'low medium high xhigh', 'gemini-3.8-flash': 'minimal low medium high', 'gemini-3.5-flash-lite': 'minimal low medium high', 'gemini-2.5-flash-lite': '' };
const limit = (kind, model) => {
  const q = (id, v) => ({ '@type': 'type.googleapis.com/google.rpc.QuotaFailure', violations: [{ quotaMetric: 'generativelanguage.googleapis.com/generate_content_free_tier_requests', quotaId: id, quotaDimensions: { location: 'global', model }, quotaValue: v }] }), r = (s) => ({ '@type': 'type.googleapis.com/google.rpc.RetryInfo', retryDelay: s });
  if (kind === 503) return err(503, 'UNAVAILABLE', 'The model is overloaded. Please try again later.');
  if (kind === 'day') return err(429, 'RESOURCE_EXHAUSTED', 'You exceeded your current quota, please check your plan and billing details.', [q('GenerateRequestsPerDayPerProjectPerModel-FreeTier', '20'), r('31s')]);
  if (kind === 'zero') return err(429, 'RESOURCE_EXHAUSTED', `You exceeded your current quota. Quota exceeded for metric: generate_content_free_tier_requests, limit: 0, model: ${model}`, [q('GenerateRequestsPerDayPerProjectPerModel-FreeTier', '0')]);
  return err(429, 'RESOURCE_EXHAUSTED', 'You exceeded your current quota.', [q('GenerateRequestsPerMinutePerProjectPerModel-FreeTier', '5'), r('42s')]);
};
const TOP = 'contents tools toolConfig safetySettings systemInstruction generationConfig cachedContent', GEN = 'maxOutputTokens thinkingConfig temperature topP topK stopSequences responseMimeType responseSchema candidateCount', PART = 'text inlineData functionCall functionResponse thought thoughtSignature toolCall toolResponse', SCHEMA = 'type description required enum format minimum maximum properties items';
export class GoogleAI {
  constructor(o = {}) { this.o = o; this.log = []; this.wrong = []; this.asked = 0; this.sigs = new Set(); this.n = 0; this.fetch = async (url, x = {}) => { const r = this.handle(String(url), x.headers || {}, x.body || ''); return new Response(r.body, { status: r.status, headers: { 'content-type': r.type } }); }; }
  no(name) { this.wrong.push(name); return err(400, 'INVALID_ARGUMENT', `Invalid JSON payload received. Unknown name "${name}": Cannot find field.`, [{ '@type': 'type.googleapis.com/google.rpc.BadRequest', fieldViolations: [{ description: `Unknown name "${name}"` }] }]); }
  bad(msg) { this.wrong.push(msg); return err(400, 'INVALID_ARGUMENT', msg); }
  schema(s) { for (const k of Object.keys(s)) if (!SCHEMA.split(' ').includes(k)) return k; if (s.type && !/^(STRING|NUMBER|INTEGER|BOOLEAN|ARRAY|OBJECT)$/.test(s.type)) return 'type ' + s.type; for (const v of Object.values(s.properties || {})) { const k = this.schema(v); if (k) return k; } return s.items ? this.schema(s.items) : ''; }
  handle(url, headers, text) {
    this.asked++; const h = {}; for (const k of Object.keys(headers)) h[k.toLowerCase()] = headers[k]; const m = /^https:\/\/generativelanguage\.googleapis\.com\/v1beta\/models\/([^:/?]+):streamGenerateContent\?alt=sse$/.exec(url); if (!m) return err(404, 'NOT_FOUND', 'Not found');
    let b; try { b = JSON.parse(text); } catch (e) { return this.bad('Invalid JSON payload received.'); } const model = decodeURIComponent(m[1]);
    for (const k of Object.keys(b)) if (!TOP.split(' ').includes(k)) return this.no(k); for (const k of Object.keys(b.generationConfig || {})) if (!GEN.split(' ').includes(k)) return this.no(k);
    if (!h['x-goog-api-key']) return err(403, 'PERMISSION_DENIED', 'Method doesn\'t allow unregistered callers. Please use API Key.');
    const state = this.o.key || 'good'; if (state === 'waking' && this.n++ < (this.o.wakes == null ? 1e9 : this.o.wakes)) return BAD.waking(); if (BAD[state] && state !== 'waking') return BAD[state]();
    if (!(model in LEVELS)) return err(404, 'NOT_FOUND', `models/${model} is not found for API version v1beta, or is not supported for generateContent.`);
    if (model === 'gemini-2.5-flash-lite' && !this.o.old25) return err(404, 'NOT_FOUND', 'This model models/gemini-2.5-flash-lite is no longer available to new users. Please update your code to use a newer model.');
    const T = (b.generationConfig || {}).thinkingConfig; if (T) { if (T.thinkingLevel && T.thinkingBudget != null) return this.bad('thinking_level and thinking_budget cannot be set together.'); if (T.thinkingLevel && !LEVELS[model].split(' ').includes(T.thinkingLevel)) return this.bad(`Thinking level ${T.thinkingLevel} is not supported for this model.`); }
    const tools = b.tools || [], fns = tools.flatMap((t) => t.functionDeclarations || []), search = tools.some((t) => t.googleSearch); for (const t of tools) for (const k of Object.keys(t)) if (!/^(functionDeclarations|googleSearch|codeExecution|urlContext)$/.test(k)) return this.no(k);
    for (const f of fns) { if (!/^[a-zA-Z_][\w.:-]{0,127}$/.test(f.name)) return this.bad('Invalid function name.'); for (const k of Object.keys(f)) if (!/^(name|description|parameters|behavior|response)$/.test(k)) return this.no(k); if (f.parameters) { if (f.parameters.type !== 'OBJECT' || !Object.keys(f.parameters.properties || {}).length) return this.bad(`functionDeclarations ${f.name}: parameters.properties should be non-empty for OBJECT type`); const k = this.schema(f.parameters); if (k) return this.no(k); } }
    if (search && fns.length && !(b.toolConfig || {}).includeServerSideToolInvocations) return this.bad('Built-in tools and function calling need include_server_side_tool_invocations.');
    if (!Array.isArray(b.contents) || !b.contents.length) return this.bad('contents is not specified'); let calls = null;
    for (const c of b.contents) {
      if (!/^(user|model)$/.test(c.role)) return this.bad('Please use a valid role: user, model.'); if (!(c.parts || []).length) return this.bad('contents.parts must not be empty.'); for (const p of c.parts) for (const k of Object.keys(p)) if (!PART.split(' ').includes(k)) return this.no(k);
      if (c.role === 'model') { const f = c.parts.filter((p) => p.functionCall); if (f.length && !this.sigs.has(f[0].thoughtSignature)) return this.bad('Function call is missing a thought_signature in functionCall parts.'); calls = f.length ? f.map((p) => p.functionCall) : null; }
      else { const r = c.parts.filter((p) => p.functionResponse); if (calls && (r.length !== calls.length || r.some((p, i) => p.functionResponse.name !== calls[i].name || p.functionResponse.id !== calls[i].id))) return this.bad('Please ensure that the number of function response parts is equal to the number of function call parts of the function call turn.'); calls = null; }
    }
    if (search && model !== 'gemini-2.5-flash-lite') return limit('zero', model); const L = (this.o.limits || {})[model] || (this.o.limits || {})['*']; if (L) return limit(L, model);
    const q = { model, body: b, search, n: this.log.length, last: b.contents[b.contents.length - 1], text: JSON.stringify(b) }; this.log.push(q);
    let a = this.o.turn ? this.o.turn(q) : 'All good, sir.'; if (a && a.status) return a; if (typeof a === 'string') a = { text: a };
    const ev = [], u = { promptTokenCount: 200, candidatesTokenCount: 20, thoughtsTokenCount: 5, totalTokenCount: 225 }, part = (parts, more) => ev.push({ candidates: [{ content: { parts, role: 'model' }, index: 0, ...(more || {}) }], usageMetadata: u, modelVersion: model, responseId: 'r' + this.asked });
    if (a.text) { const k = Math.ceil(a.text.length / 2); part([{ text: a.text.slice(0, k) }]); if (a.text.length > k) part([{ text: a.text.slice(k) }]); }
    if (a.calls) a.calls.forEach((c, i) => { const sig = i ? null : 'sig' + this.asked; if (sig) this.sigs.add(sig); part([{ functionCall: { name: c.name, args: c.args || {}, id: 'call' + this.asked + i }, ...(sig ? { thoughtSignature: sig } : {}) }]); });
    part([{ text: '' }], { finishReason: 'STOP', ...(a.web ? { groundingMetadata: { webSearchQueries: a.web.queries, searchEntryPoint: { renderedContent: '<div>chip</div>' }, groundingChunks: a.web.pages.map((p) => ({ web: { uri: 'https://vertexaisearch.cloud.google.com/grounding-api-redirect/' + encodeURIComponent(p), title: p } })), groundingSupports: [] } } : {}) });
    return { status: 200, type: 'text/event-stream', body: ev.map((e) => 'data: ' + JSON.stringify(e) + '\r\n\r\n').join('') };
  }
}
export default GoogleAI;
