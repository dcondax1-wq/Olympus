// The Chart and Obsidian tiles of Home (owner 2026-12-30: "little box square like all the other things are"). One small ray tracer, nothing downloaded.
//   g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp two_tiles.cpp -o two_tiles && ./two_tiles chart|obsidian OUTDIR FRAMES SPP [first last]
// The move goes there and back on a cosine, so FRAMES/2+1 pictures make the whole loop (two_tiles.sh joins them).
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
struct V { float x, y, z; V(float a = 0) : x(a), y(a), z(a) {} V(float a, float b, float c) : x(a), y(b), z(c) {} };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; } static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; } static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; } static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V norm(V a) { return a * (1.f / std::sqrt(dot(a, a) + 1e-20f)); } static inline float sat(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static inline float ss(float a, float b, float x) { x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x); }
struct Rng { unsigned s; float f() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s >> 8) * (1.f / 16777216.f); } };
static inline float fres(float c, float f0) { float k = 1 - sat(c), k2 = k * k; return f0 + (1 - f0) * k2 * k2 * k; }
static const float PI = 3.14159265f;

struct Cap { V a, b; float r; V c; };                          // a glowing thread or dot: light only, it hides nothing
static V glow(const std::vector<Cap> &L, V o, V d, float tmax, float soft) {
  V s; for (const Cap &c : L) {
    V ba = c.b - c.a, oa = o - c.a; float baba = dot(ba, ba), bd = dot(ba, d), oaba = dot(oa, ba), od = dot(oa, d), k = baba - bd * bd, u, t;
    u = k > 1e-7f ? sat((oaba - od * bd) / k) : 0; t = u * bd - od; if (t < 0) { t = 0; u = baba > 0 ? sat(oaba / baba) : 0; } if (t > tmax) continue;
    V q = oa + d * t - ba * u; float dist2 = dot(q, q), r = c.r + soft * t; s = s + c.c * std::exp(-dist2 / (r * r)) * (c.r / r); } return s; }

// ------------------------------------------------------------------ the chart: glass candles on a wet black floor
struct Box { V lo, hi; bool up; float k; }; static std::vector<Box> B; static std::vector<Cap> WICK; static float PRICE;
static void chartScene(float w) {
  B.clear(); WICK.clear(); const float O[] = {.62f, .98f, .86f, 1.22f, 1.60f, 1.42f, 1.30f, 1.66f, 2.02f}, C[] = {1.02f, .80f, 1.30f, 1.68f, 1.38f, 1.24f, 1.74f, 2.10f, 2.02f}, H[] = {1.14f, 1.08f, 1.40f, 1.86f, 1.74f, 1.52f, 1.82f, 2.24f, 2.2f}, L[] = {.50f, .66f, .74f, 1.12f, 1.26f, 1.08f, 1.20f, 1.58f, 1.9f};
  for (int i = 0; i < 9; i++) { const float dn = .34f; float x = (i - 4.4f) * .47f, o = O[i] - dn, c = C[i] - dn, h = H[i] - dn, l = L[i] - dn; if (i == 8) { o = 1.62f; l = 1.52f; c = 1.76f + .34f * w; h = std::max(1.98f, c + .06f); PRICE = c; } bool up = c >= o; float hw = .135f, k = .34f + .40f * i / 8.f; if (i == 8) k = 1.25f;
    B.push_back({{x - hw, std::min(o, c), -hw}, {x + hw, std::max(o, c), hw}, up, k}); V col = up ? V(.36f, .78f, 1.25f) * (1.9f * k) : V(.30f, .38f, .66f) * .55f;
    WICK.push_back({{x, l, 0}, {x, std::min(o, c), 0}, .0085f, col}); WICK.push_back({{x, std::max(o, c), 0}, {x, h, 0}, .0085f, col}); }
  WICK.push_back({{-9, PRICE, -.32f}, {9, PRICE, -.32f}, .0045f, V(.35f, .75f, 1.2f) * .8f}); }
static V envBlue(V d) { float up = sat(d.y), a = std::exp(-std::pow((d.y - .52f) / .09f, 2.f)) * ss(-.1f, .7f, d.x * .8f + d.z * -.3f), b = std::exp(-std::pow((d.y - .16f) / .10f, 2.f)) * std::exp(-std::pow((d.x + .1f) / .55f, 2.f)) * (d.z < 0);
  return V(.0015f, .003f, .007f) + V(.55f, .72f, 1.f) * (a * .8f) + V(.02f, .07f, .18f) * (b * .28f) + V(.002f, .004f, .01f) * up; }
static bool hitBox(const Box &b, V o, V d, float &t0, float &t1, V &n) {
  V i(1 / (d.x + 1e-9f), 1 / (d.y + 1e-9f), 1 / (d.z + 1e-9f)); V a = (b.lo - o) * i, c = (b.hi - o) * i; V mn(std::min(a.x, c.x), std::min(a.y, c.y), std::min(a.z, c.z)), mx(std::max(a.x, c.x), std::max(a.y, c.y), std::max(a.z, c.z));
  t0 = std::max(mn.x, std::max(mn.y, mn.z)); t1 = std::min(mx.x, std::min(mx.y, mx.z)); if (t0 >= t1 || t1 < 1e-3f) return false; if (t0 == mn.x) n = V(d.x > 0 ? -1 : 1, 0, 0); else if (t0 == mn.y) n = V(0, d.y > 0 ? -1 : 1, 0); else n = V(0, 0, d.z > 0 ? -1 : 1); return true; }
static float edge(const Box &b, V p) { float e[3] = {std::min(p.x - b.lo.x, b.hi.x - p.x), std::min(p.y - b.lo.y, b.hi.y - p.y), std::min(p.z - b.lo.z, b.hi.z - p.z)}; std::sort(e, e + 3); return e[1]; }
static V chartRay(V o, V d, Rng &R, int depth) {
  V out, thr(1); for (int k = depth; k < 9; k++) {
    float best = 1e9f, far = 0; V n; int id = -1; for (int i = 0; i < (int)B.size(); i++) { float a, b; V m; if (hitBox(B[i], o, d, a, b, m) && a > 1e-3f && a < best) { best = a; far = b; n = m; id = i; } }
    float tf = d.y < -1e-5f ? -o.y / d.y : 1e9f; float stop = std::min(best, tf); out = out + thr * glow(WICK, o, d, stop, .0008f); if (stop > 1e8f) return out + thr * envBlue(d);
    if (tf < best) { V p = o + d * tf; float rp = std::sin(p.x * 7.3f + p.z * 3.1f) * .010f + std::sin(p.z * 23.f + p.x * 4.f) * .012f; V m = norm(V(rp + (R.f() - .5f) * .05f, 1, (R.f() - .5f) * .09f + rp * .6f)); float c = -dot(d, m), f = fres(c, .06f) * .95f + .07f; float fog = std::exp(-dot(p, p) * .035f);
      float gx = std::fabs(p.x * 1.5f - std::round(p.x * 1.5f)), gz = std::fabs(p.z * 1.5f - std::round(p.z * 1.5f)); out = out + thr * V(.05f, .13f, .30f) * (.16f * fog * (ss(.02f, .0f, gx) + ss(.02f, .0f, gz)));
      thr = thr * (f * .75f * fog); d = norm(d + m * (2 * c)); if (d.y < .001f) d.y = .001f; o = p + V(0, 1e-3f, 0); if (thr.z < .004f) return out; continue; }
    const Box &b = B[id]; V p = o + d * best, q = o + d * far; float c = -dot(d, n), f = fres(c, .05f), h = sat((p.y - b.lo.y) / (b.hi.y - b.lo.y)); V tint = b.up ? V(.20f, .62f, 1.15f) : V(.16f, .20f, .40f);
    float e1 = edge(b, p), e2 = edge(b, q), line = std::exp(-e1 * e1 / (.0075f * .0075f)) + .55f * std::exp(-e2 * e2 / (.0095f * .0095f)), halo = std::exp(-e1 / .045f);
    if (b.up) out = out + thr * (V(.50f, .86f, 1.3f) * (line * 1.75f * b.k) + tint * ((.03f + .34f * h * h * h + .34f * halo * (.4f + .6f * h)) * b.k)); else out = out + thr * (V(.42f, .52f, .86f) * (line * .40f) + tint * (.012f + .06f * halo));
    if (R.f() < std::max(f, .12f)) { thr = thr * (f / std::max(f, .12f)); d = norm(d + n * (2 * c)); o = p + n * 1e-3f; } else { float g = b.up ? .46f : .34f; thr = thr * V(g * .55f, g * .85f, g) * ((1 - f) / (1 - std::max(f, .12f))); o = q + d * 1e-3f; } }
  return out; }

// ------------------------------------------------------------------ obsidian: a shard of black violet glass, his linked notes inside it
struct Pl { V n; float d; }; static std::vector<Pl> P; static std::vector<Cap> IN, OUTS; static V AX, AY(0, 1, 0), AZ;
static V rot(V p, float a) { float c = std::cos(a), s = std::sin(a); return {p.x * c + p.z * s, p.y, -p.x * s + p.z * c}; }
static void stoneScene(float yaw) {
  P.clear(); IN.clear(); OUTS.clear(); auto add = [&](float az, float el, float d) { az *= PI / 180; el *= PI / 180; P.push_back({rot(V(std::cos(el) * std::cos(az), std::sin(el), std::cos(el) * std::sin(az)), yaw), d}); };
  add(8, -5, .62f); add(63, -3, .55f); add(118, -6, .60f); add(171, -4, .57f); add(232, -5, .60f); add(297, -4, .54f);                              // the sides lean out towards the shoulder
  add(35, 40, .93f); add(100, 33, .88f); add(160, 47, 1.0f); add(215, 36, .90f); add(275, 44, .97f); add(330, 34, .89f); add(70, 66, 1.17f);            // the broken point
  add(20, -46, .92f); add(95, -52, .98f); add(165, -44, .92f); add(240, -50, .95f); add(310, -45, .90f);                                               // the foot
  Rng r{77123u}; std::vector<V> N, F; for (int t = 0; t < 4000 && N.size() < 21; t++) { V p((r.f() - .5f) * 1.0f, (r.f() - .5f) * 2.0f, (r.f() - .5f) * 1.0f), q = rot(p, yaw); bool ok = true; for (auto &h : P) if (dot(h.n, q) > h.d - .13f) ok = false; for (V m : N) { V e = m - p; if (dot(e, e) < .055f) ok = false; } if (ok) N.push_back(p); }
  auto link = [&](std::vector<V> &A, std::vector<Cap> &L, float far, float rr, V c, float dotr, V dc, bool turn) { for (size_t i = 0; i < A.size(); i++) { V a = turn ? rot(A[i], yaw) : A[i]; float big = i % 5 == 0 ? 1.7f : 1.f; L.push_back({a, a, dotr * big, dc * (big > 1 ? 1.5f : 1.f)}); for (size_t j = i + 1; j < A.size(); j++) { V e = A[j] - A[i]; if (dot(e, e) < far * far) L.push_back({a, turn ? rot(A[j], yaw) : A[j], rr, c}); } } };
  link(N, IN, .43f, .0040f, V(.62f, .34f, 1.3f) * .50f, .0125f, V(1.20f, .88f, 1.9f) * 2.6f, true);
  Rng s{9917u}; for (int t = 0; t < 4000 && F.size() < 26; t++) { V p((s.f() - .5f) * 4.6f, -.5f + s.f() * 2.2f, -1.9f + s.f() * 1.6f); if (p.x * p.x < .75f && p.y < 1.1f) continue; bool ok = true; for (V m : F) { V e = m - p; if (dot(e, e) < .14f) ok = false; } if (ok) F.push_back(p); }
  for (V &p : F) p = rot(p, yaw * .22f); link(F, OUTS, .74f, .0034f, V(.40f, .24f, .95f) * .16f, .010f, V(.80f, .60f, 1.5f) * .60f, false); }
static V envViolet(V d) {                                      // three soft boxes: a tall cool one left, a violet one right, a thin one above
  auto box = [&](V c, V u, V v, float su, float sv, float soft) { float k = dot(d, c); if (k <= .02f) return 0.f; float a = std::fabs(dot(d, u) / k), b = std::fabs(dot(d, v) / k); return ss(su + soft, su, a) * ss(sv + soft, sv, b); };
  V l = norm(V(-.93f, .18f, .42f)), r = norm(V(.90f, .10f, .05f)), t = norm(V(.12f, .95f, -.25f)), bk = norm(V(-.35f, .25f, -.9f)); V up(0, 1, 0);
  float a = box(l, norm(cross(up, l)), up, .16f, .75f, .22f), b = box(r, norm(cross(up, r)), up, .30f, .60f, .35f), c = box(t, V(1, 0, 0), V(0, 0, 1), .55f, .10f, .16f), e = box(bk, norm(cross(up, bk)), up, .22f, .5f, .4f);
  return V(.006f, .004f, .012f) + V(.86f, .84f, 1.12f) * (a * 1.55f) + V(.50f, .16f, 1.15f) * (b * 1.5f) + V(.80f, .66f, 1.2f) * (c * 1.1f) + V(.30f, .10f, .85f) * (e * .85f); }
static bool stone(V o, V d, float &t0, int &i0, float &t1, int &i1) { t0 = -1e9f; t1 = 1e9f; i0 = i1 = -1; for (int i = 0; i < (int)P.size(); i++) { float k = dot(P[i].n, d), h = P[i].d - dot(P[i].n, o); if (std::fabs(k) < 1e-7f) { if (h < 0) return false; continue; } float t = h / k; if (k < 0) { if (t > t0) { t0 = t; i0 = i; } } else if (t < t1) { t1 = t; i1 = i; } } return t0 < t1 && t1 > 1e-3f; }
static float rim(V p, int id) { float m = 1e9f; for (int j = 0; j < (int)P.size(); j++) if (j != id) { float c = dot(P[j].n, P[id].n), s = std::sqrt(std::max(1e-4f, 1 - c * c)), h = (P[j].d - dot(P[j].n, p)) / s; if (h < m) m = h; } return m; }
static V stoneRay(V o, V d, Rng &R) {
  const float FL = -1.06f, IOR = 1.5f; V out, thr(1); bool in = false, wet = false; for (int k = 0; k < 12; k++) {
    float a, b; int ia, ib; bool h = stone(o, d, a, ia, b, ib);
    if (in) { if (!h || ib < 0) return out; V p = o + d * b, n = P[ib].n; out = out + thr * glow(IN, o, d, b, 0); V ab(std::exp(-b * 2.1f), std::exp(-b * 3.3f), std::exp(-b * 1.15f)); thr = thr * ab; float e = rim(p, ib); out = out + thr * V(.50f, .26f, 1.2f) * (.20f * std::exp(-e * e / (.008f * .008f)));
      float c = dot(d, n), s2 = IOR * IOR * (1 - c * c), f = 1; if (s2 < 1) f = fres(std::sqrt(1 - s2), .04f); if (R.f() < f) { d = norm(d - n * (2 * c)); o = p - n * 1e-3f; } else { float ct = std::sqrt(1 - s2); d = norm(d * IOR + n * (ct - IOR * c)); o = p + n * 1e-3f; in = false; } if (thr.z < .01f) return out; continue; }
    bool hs = h && a > 1e-3f; float tf = d.y < -1e-5f ? (FL - o.y) / d.y : 1e9f, stop = std::min(hs ? a : 1e9f, tf); out = out + thr * glow(OUTS, o, d, stop, .0012f); if (stop > 1e8f) return out + thr * (k ? envViolet(d) * (wet ? .10f : 1.f) : V(.002f, .0015f, .004f) + V(.05f, .016f, .13f) * (.30f * ss(-.02f, .20f, d.y) * std::exp(-(d.x * d.x * 9.f + (d.y + .02f) * (d.y + .02f) * 14.f))));
    if (!hs || tf < a) { wet = true; V p = o + d * tf; float w = std::sin(p.x * 9.f + p.z * 5.f) * .008f + std::sin(p.z * 27.f) * .010f; V m = norm(V(w + (R.f() - .5f) * .05f, 1, w + (R.f() - .5f) * .10f)); float c = -dot(d, m), f = fres(c, .05f) + .10f, fog = std::exp(-(p.x * p.x + p.z * p.z) * .10f); out = out + thr * V(.045f, .012f, .12f) * (.10f * std::exp(-(p.x * p.x + p.z * p.z) * 1.6f)); thr = thr * (f * fog); d = norm(d + m * (2 * c)); if (d.y < .002f) d.y = .002f; o = p + V(0, 1e-3f, 0); if (thr.z < .006f) return out; if (k > 5) return out; continue; }
    V p = o + d * a, n = P[ia].n; wet = false; float c = -dot(d, n), f = fres(c, .085f), e = rim(p, ia); out = out + thr * (V(.78f, .60f, 1.4f) * (.62f * std::exp(-e * e / (.0045f * .0045f))) + V(.26f, .08f, .62f) * (.05f * std::exp(-e / .04f)));
    if (R.f() < std::max(f, .3f)) { thr = thr * (f / std::max(f, .3f)); d = norm(d + n * (2 * c)); o = p + n * 1e-3f; } else { thr = thr * ((1 - f) / (1 - std::max(f, .3f))); float r = 1 / IOR, ct = std::sqrt(std::max(0.f, 1 - r * r * (1 - c * c))); d = norm(d * r + n * (r * c - ct)); o = p - n * 1e-3f; in = true; } }
  return out; }

// ------------------------------------------------------------------ camera, bloom, file
static void blur(std::vector<V> &a, int w, int h, float s) { int r = (int)(s * 3); std::vector<float> k(r + 1); float t = 0; for (int i = 0; i <= r; i++) { k[i] = std::exp(-i * i / (2 * s * s)); t += i ? 2 * k[i] : k[i]; } for (auto &x : k) x /= t; std::vector<V> b(a.size());
#pragma omp parallel for
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { V v = a[y * w + x] * k[0]; for (int i = 1; i <= r; i++) v = v + (a[y * w + std::min(w - 1, x + i)] + a[y * w + std::max(0, x - i)]) * k[i]; b[y * w + x] = v; }
#pragma omp parallel for
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { V v = b[y * w + x] * k[0]; for (int i = 1; i <= r; i++) v = v + (b[std::min(h - 1, y + i) * w + x] + b[std::max(0, y - i) * w + x]) * k[i]; a[y * w + x] = v; } }
int main(int c, char **v) {
  bool chart = !std::strcmp(v[1], "chart"); int N = atoi(v[3]), spp = atoi(v[4]), W = 600, H = 666, a = c > 5 ? atoi(v[5]) : 0, b = c > 6 ? atoi(v[6]) : N / 2; std::vector<V> px(W * H), gl;
  for (int fr = a; fr <= b; fr++) {
    float w = .5f - .5f * std::cos(2 * PI * fr / N); V eye, at; float fov, lens; if (chart) { chartScene(w); eye = V(3.20f - .26f * w, 1.16f + .08f * w, 4.55f - .10f * w); at = V(.50f, .80f, 0); fov = 35; lens = .022f; } else { stoneScene((-19 + 38 * w) * PI / 180 + .35f); eye = V(0, .30f, 5.9f - .18f * w); at = V(0, -.37f, 0); fov = 35; lens = .012f; }
    V f = norm(at - eye), r = norm(cross(f, V(0, 1, 0))), u = cross(r, f); float T = std::tan(fov * PI / 360), focus = std::sqrt(dot(at - eye, at - eye)) - (chart ? .25f : .5f);
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { Rng R{(unsigned)(x * 73856093u ^ y * 19349663u ^ 83492791u) | 1u}; for (int i = 0; i < 6; i++) R.f(); V s; for (int i = 0; i < spp; i++) { float X = ((x + R.f()) / W * 2 - 1) * T * W / H, Y = (1 - (y + R.f()) / H * 2) * T, la = R.f() * 2 * PI, lr = std::sqrt(R.f()) * lens; V p = eye + (f + r * X + u * Y) * focus, o = eye + r * (std::cos(la) * lr) + u * (std::sin(la) * lr); V z = chart ? chartRay(o, norm(p - o), R, 0) : stoneRay(o, norm(p - o), R); float m = std::max(z.x, std::max(z.y, z.z)); if (!(z.x + z.y + z.z < 1e6f && z.x + z.y + z.z >= 0)) continue; if (m > 6) z = z * (6 / m); s = s + z; } px[y * W + x] = s * (1.f / spp); }
    V none; gl.assign(W * H, none); for (float s : {3.f, 11.f, 34.f}) { std::vector<V> t = px; for (V &q : t) { float m = std::max(q.x, std::max(q.y, q.z)); q = q * ss(.25f, 1.4f, m); } blur(t, W, H, s); float g = s < 5 ? .26f : s < 20 ? .17f : .13f; for (int i = 0; i < W * H; i++) gl[i] = gl[i] + t[i] * g; }
    char fn[512]; std::snprintf(fn, sizeof fn, "%s/%04d.ppm", v[2], fr); FILE *o = std::fopen(fn, "wb"); std::fprintf(o, "P6\n%d %d\n255\n", W, H); Rng D{12345u + fr}; for (int i = 0; i < W * H; i++) { V q = px[i] + gl[i]; float xx = (i % W) / (float)W - .5f, yy = (i / W) / (float)H - .5f, vg = 1 - .55f * (xx * xx + yy * yy) * 1.6f; float z[3] = {q.x * vg, q.y * vg, q.z * vg}; unsigned char e[3]; for (int k = 0; k < 3; k++) { float t = z[k] * 1.05f; t = t * (2.51f * t + .03f) / (t * (2.43f * t + .59f) + .14f); t = std::pow(sat(t), 1 / 2.2f); e[k] = (unsigned char)std::min(255.f, std::max(0.f, t * 255 + D.f())); } std::fwrite(e, 1, 3, o); } std::fclose(o); std::fprintf(stderr, "%d ", fr); }
}
