// Rebuild one contract's order book order by order and write study tables to a TEMP folder (never into the repo).
// g++ -O2 -o book book.cpp ; ./book nq.bin outdir
// F (fill) and T (print) never touch the book: the C or M that follows does. "Before" = before the first record of the event.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
typedef uint64_t u64; typedef int64_t i64; typedef uint32_t u32;
#pragma pack(push, 1)
struct R { u64 te, tr, oid; int32_t px; u32 sz; uint8_t a, s, fl, pad; u32 rg; };
struct Grid { i64 t; int bid, ask, bs, as, bn, an, d10b, d10a, d20b, d20a, d40b, d40a;
  int buy, sell, nbuy, nsell, sbuy, ssell, lbuy, lsell; int ofi, addb, adda, canb, cana, refb, refa;
  int nadd, ncan, nmod, bigb, biga; int hi2, lo2; float twspread; float cb[6], cs[6]; };            // hi2/lo2: 2 x mid in ticks
struct Trade { i64 t; int side, vol, p0, p1, n, stop, rest; i64 age; int bid, ask, bs, as, prevpx, bid1, ask1; i64 oid; };
struct Ord { i64 t0, t1; int side, size, maxshown, dist0, dist1, nmod, nmove, filled, refills, end, snap; };  // end 0 alive 1 cancel 2 filled
struct Fill { i64 t, tq; int side, px, sz, bid, ask, stop_agg, shown; };
struct Ep { i64 t0, t1; int side, px, d0, vol, can, add, ref, end; };   // end 1 level gone (price through) 2 better price came 3 other
struct Hit { i64 t; int side, px, V, left, d0; i64 t0; };
struct Tick { i64 t; int bid, ask, bs, as, d10b, d10a; i64 ofi, net; };        // the best prices after every event, US day only
struct Big { i64 t; int side, px, sz, dist, bid, ask; i64 oid; int isnew; };
#pragma pack(pop)
struct O { int px, sz; char s; u64 pr; int idx; };
const int NP = 1300000;                       // price ticks
int S[2][NP], C[2][NP];                      // size and order count per level; 0 = bid, 1 = ask
set<pair<u64, u64>> Q[2][NP];                // queue: (priority, order id)
int best[2] = {0, NP - 1};                   // 0 / NP-1 = empty
static const int SW[6] = {1, 5, 10, 20, 50, 100};
template <class T> void put(const string& p, const vector<T>& v) { FILE* f = fopen(p.c_str(), "wb"); fwrite(v.data(), sizeof(T), v.size(), f); fclose(f); }
void change(int s, int px, int dz, int dn) {
  S[s][px] += dz; C[s][px] += dn;
  if (S[s][px] > 0) { if (s == 0 ? px > best[0] : px < best[1]) best[s] = px; }
  else if (px == best[s]) { if (s == 0) while (best[0] > 0 && S[0][best[0]] <= 0) best[0]--; else while (best[1] < NP - 1 && S[1][best[1]] <= 0) best[1]++; }
}
int within(int s, int n) { int z = 0; for (int k = 0; k < n; k++) { int p = s ? best[1] + k : best[0] - k; if (p > 0 && p < NP) z += S[s][p]; } return z; }
float sweep(int s, int n) {                  // average distance from the mid, in ticks, to take n contracts from side s
  double mid = (best[0] + best[1]) / 2.0, c = 0; int left = n, p = best[s];
  for (int k = 0; k < 2000 && left > 0 && p > 0 && p < NP; k++, p += s ? 1 : -1) { int q = min(left, S[s][p]); c += q * fabs(p - mid); left -= q; }
  return left ? -1 : c / n;
}
int main(int argc, char** argv) {
  string out = argv[2]; FILE* f = fopen(argv[1], "rb"); fseek(f, 0, 2); long n = ftell(f) / sizeof(R); rewind(f);
  vector<R> d(n); if (fread(d.data(), sizeof(R), n, f) != (size_t)n) return 1; fclose(f);
  unordered_map<u64, O> B; B.reserve(1 << 16);
  vector<Grid> G; vector<Trade> T; vector<Ord> L; vector<Fill> F; vector<Ep> E; vector<Hit> H; vector<Big> K; vector<Tick> M; M.reserve(16000000); i64 cofi = 0, cnet = 0; L.reserve(9000000);
  map<string, long> chk; static double prof[2][120][400]; static long pn[2][120][400]; memset(prof, 0, sizeof prof); memset(pn, 0, sizeof pn);
  const i64 SEC = 1000000000LL; i64 now = 0, next = 0; Grid g; auto zero = [&]() { memset(&g, 0, sizeof g); g.hi2 = -1; g.lo2 = 1 << 30; }; zero();
  double spi = 0; i64 last = 0; u64 maxid = 0; int lastpx = 0; Ep ep[2]; memset(ep, 0, sizeof ep);
  i64 open18 = 1787522400LL * SEC;           // Sun 18:00 ET = 22:00 UTC
  auto emit = [&](i64 t) {
    g.t = t; g.bid = best[0]; g.ask = best[1];
    if (best[0] > 0 && best[1] < NP - 1) {
      g.bs = S[0][best[0]]; g.as = S[1][best[1]]; g.bn = C[0][best[0]]; g.an = C[1][best[1]];
      g.d10b = within(0, 10); g.d10a = within(1, 10); g.d20b = within(0, 20); g.d20a = within(1, 20); g.d40b = within(0, 40); g.d40a = within(1, 40);
      for (int k = 0; k < 6; k++) { g.cb[k] = sweep(1, SW[k]); g.cs[k] = sweep(0, SW[k]); }
      i64 sod = (t / SEC) % 86400;           // UTC seconds; RTH = 13:30-20:00
      if (t > open18 + 6 * 3600 * SEC && sod >= 48600 && sod < 72000)
        for (int s = 0; s < 2; s++) for (int k = 0; k < 120; k++) { int p = s ? best[1] + k : best[0] - k; prof[s][k][p % 400] += S[s][p]; pn[s][k][p % 400]++; }
    }
    spi += (double)(t - last) * (best[1] - best[0]); g.twspread = spi / SEC; spi = 0; last = t; G.push_back(g); zero();
  };
  long i = 0;
  while (i < n) {
    long j = i; while (j < n - 1 && !(d[j].fl & 128)) j++;
    j++;                                     // event = [i, j)
    bool snap = d[i].fl & 32; i64 t = d[i].te; if (snap || t < now) t = now;
    bool live = t >= open18;
    if (live) { if (!next) { next = open18 + SEC; last = open18; } while (t > next) { emit(next); next += SEC; } spi += (double)(t - last) * (best[1] - best[0]); last = t; }
    now = t;
    int b0 = best[0], a0 = best[1], bs0 = S[0][b0], as0 = S[1][a0];
    size_t T0 = T.size(); int walk[2] = {a0, b0}; map<int, u64> lastpr; bool stopagg = false; u64 aggid = 0;
    unordered_map<u64, int> filled;          // fills in this event by order
    for (long k = i; k < j; k++) {
      R& r = d[k];
      if (r.a == 'R') { B.clear(); for (int s = 0; s < 2; s++) for (int p = 0; p < NP; p++) { S[s][p] = C[s][p] = 0; Q[s][p].clear(); } best[0] = 0; best[1] = NP - 1; continue; }
      int s = r.s == 'A'; auto it = B.find(r.oid);
      if (r.a == 'T') {
        int sd = r.s == 'B' ? 1 : r.s == 'A' ? -1 : 0; bool rest = it != B.end(); i64 age = (i64)maxid - (i64)r.oid; bool st = !rest && age > 1000; aggid = r.oid; stopagg = st;
        if (live) {
          if (sd) { int w = sd > 0 ? 0 : 1; if (T.size() == T0) chk[r.px == walk[w] ? "print1 at best" : (sd > 0 ? r.px > walk[w] : r.px < walk[w]) ? "print1 beyond best" : "print1 inside"]++;
            else chk[(sd > 0 ? r.px >= b0 : r.px <= a0) ? "later print ok side" : "later print wrong side"]++; } else chk["print no side"]++;
          if (T.size() > T0 && T.back().oid == (i64)r.oid && T.back().side == sd) { T.back().vol += r.sz; T.back().p1 = r.px; T.back().n++; }
          else T.push_back({t, sd, (int)r.sz, r.px, r.px, 1, st, rest, age, b0, a0, bs0, as0, lastpx, 0, 0, (i64)r.oid});
          if (sd > 0) { g.buy += r.sz; g.nbuy++; if (st) g.sbuy += r.sz; } else if (sd < 0) { g.sell += r.sz; g.nsell++; if (st) g.ssell += r.sz; }
        }
        lastpx = r.px; chk["T contracts"] += live ? r.sz : 0; continue;
      }
      if (r.a == 'F') {
        if (r.oid == aggid) { chk["F of the aggressor itself"]++; continue; }
        filled[r.oid] += r.sz;
        if (it == B.end()) { chk["F order missing"]++; continue; }
        O& o = it->second;
        if (live) {
          chk["F contracts"] += r.sz;
          chk[o.px == r.px ? "F price ok" : "F price wrong"]++;
          int key = r.px * 2 + s; u64 pr = o.pr;
          if (!lastpr.count(key)) chk[!Q[s][r.px].empty() && Q[s][r.px].begin()->second == r.oid ? "F first in queue" : "F not first in queue"]++;
          else chk[pr >= lastpr[key] ? "F next in order" : "F next out of order"]++;
          lastpr[key] = pr;
          F.push_back({t, (i64)d[pr].te, s ? -1 : 1, r.px, (int)r.sz, b0, a0, stopagg, L[o.idx].maxshown});
          if (r.px == ep[s].px) ep[s].vol += r.sz;
        }
        L[o.idx].filled += r.sz; continue;
      }
      if (r.a == 'A' || r.a == 'M') {
        bool isnew = it == B.end(); int oldpx = -1, oldsz = 0, f0 = filled.count(r.oid) ? filled[r.oid] : 0, own = best[s];
        if (isnew) {
          L.push_back({t, 0, s ? -1 : 1, (int)r.sz, (int)r.sz, own > 0 && own < NP - 1 ? (s ? r.px - own : own - r.px) : 99999, 0, 0, 0, 0, 0, 0, snap || !live});
          O o = {r.px, (int)r.sz, (char)s, (u64)k, (int)L.size() - 1}; B[r.oid] = o; Q[s][r.px].insert({k, r.oid}); change(s, r.px, r.sz, 1);
          if (r.oid > maxid) maxid = r.oid;
          if (live) { g.nadd++; if (abs(r.px - own) < 10 || (s ? r.px < own : r.px > own)) (s ? g.adda : g.addb) += r.sz; if (r.px == ep[s].px) ep[s].add += r.sz; }
        } else {
          O& o = it->second; oldpx = o.px; oldsz = o.sz; Ord& l = L[o.idx]; bool ref = f0 > 0 && r.px == oldpx && (int)r.sz > oldsz - f0; bool requeue = r.px != oldpx || (int)r.sz > oldsz || ref;
          if (live) { if (!f0) g.nmod++; }
          if (ref) { l.refills++; int z = r.sz - max(0, oldsz - f0); if (live) { (s ? g.refa : g.refb) += z; if (r.px == ep[s].px) ep[s].ref += z; } }
          else if (r.px != oldpx) { l.nmove++; l.nmod++;
            if (live) { if (abs(oldpx - own) < 10) (s ? g.cana : g.canb) += oldsz; if (oldpx == ep[s].px) ep[s].can += oldsz;
              if (abs(r.px - own) < 10 || (s ? r.px < own : r.px > own)) (s ? g.adda : g.addb) += r.sz; if (r.px == ep[s].px) ep[s].add += r.sz; } }
          else if (!f0) l.nmod++;
          l.maxshown = max(l.maxshown, (int)r.sz);
          if (requeue) { Q[s][oldpx].erase({o.pr, r.oid}); o.pr = k; Q[s][r.px].insert({k, r.oid}); }
          o.px = r.px; o.sz = r.sz; change(s, r.px, r.sz, 1); change(s, oldpx, -oldsz, -1);
        }
        int dist = own > 0 && own < NP - 1 ? (s ? r.px - own : own - r.px) : 99999;
        if (live && !snap && r.sz >= 20 && dist <= 10 && (isnew || r.px != oldpx)) { K.push_back({t, s ? -1 : 1, r.px, (int)r.sz, dist, b0, a0, (i64)r.oid, isnew}); (s ? g.biga : g.bigb) += r.sz; }
        continue;
      }
      if (r.a == 'C') {
        if (it == B.end()) { chk["C missing"]++; continue; }
        O& o = it->second; int f0 = filled.count(r.oid) ? filled[r.oid] : 0; bool byfill = f0 > 0; Ord& l = L[o.idx]; int own = best[s];
        if (live && !byfill) { g.ncan++; if (abs(o.px - own) < 10) (s ? g.cana : g.canb) += r.sz; if (o.px == ep[s].px) ep[s].can += r.sz; }
        l.t1 = t; l.end = byfill ? 2 : 1; l.dist1 = own > 0 && own < NP - 1 ? (s ? o.px - own : own - o.px) : 99999;
        Q[s][o.px].erase({o.pr, r.oid}); change(s, o.px, -min<int>(r.sz, o.sz), -1); B.erase(it);
      }
    }
    if (live) {
      int b1 = best[0], a1 = best[1]; chk[b1 < a1 ? "event end not crossed" : "event end crossed or locked"]++;
      for (size_t k = T0; k < T.size(); k++) { T[k].bid1 = b1; T[k].ask1 = a1; if (T[k].vol >= 10) { if (T[k].side > 0) g.lbuy += T[k].vol; else if (T[k].side < 0) g.lsell += T[k].vol; } }
      // order flow imbalance of the best prices (Cont, Kukanov, Stoikov), per event
      int bs1 = S[0][b1], as1 = S[1][a1]; int of = (b1 >= b0 ? bs1 : 0) - (b1 <= b0 ? bs0 : 0) - (a1 <= a0 ? as1 : 0) + (a1 >= a0 ? as0 : 0); g.ofi += of; cofi += of;
      for (size_t k = T0; k < T.size(); k++) cnet += T[k].side * T[k].vol;
      if (t >= open18 + 55500 * SEC && t < open18 + 79200 * SEC) M.push_back({t, b1, a1, bs1, as1, within(0, 10), within(1, 10), cofi, cnet});
      g.hi2 = max(g.hi2, a1 + b1); g.lo2 = min(g.lo2, a1 + b1);
      for (int s = 0; s < 2; s++) {
        static int seen[2]; int v0 = ep[s].vol;
        if (ep[s].t0) {
          for (int V : {5, 10, 20, 50, 100}) if (seen[s] < V && v0 >= V) H.push_back({t, s ? 1 : -1, ep[s].px, V, best[s] == ep[s].px ? S[s][best[s]] : 0, ep[s].d0, ep[s].t0}); 
          seen[s] = v0; }
        if (best[s] != ep[s].px || !ep[s].t0) {
          if (ep[s].t0) { ep[s].t1 = t; bool through = s ? best[1] > ep[s].px : best[0] < ep[s].px; ep[s].end = through ? 1 : 2; E.push_back(ep[s]); }
          ep[s] = {t, 0, s ? 1 : -1, best[s], S[s][best[s]], 0, 0, 0, 0, 0}; seen[s] = 0;
        }
      }
    }
    i = j;
  }
  for (auto& x : B) { Ord& l = L[x.second.idx]; if (!l.end) l.t1 = now; }
  put(out + "/grid.bin", G); put(out + "/trades.bin", T); put(out + "/orders.bin", L); put(out + "/fills.bin", F); put(out + "/episodes.bin", E); put(out + "/hits.bin", H); put(out + "/bigs.bin", K); put(out + "/ticks.bin", M);
  FILE* p = fopen((out + "/profile.txt").c_str(), "w"); for (int s = 0; s < 2; s++) for (int k = 0; k < 120; k++) for (int m = 0; m < 400; m++) if (pn[s][k][m]) fprintf(p, "%d %d %d %.0f %ld\n", s, k, m, prof[s][k][m], pn[s][k][m]); fclose(p);
  // order id -> entry time, one point a second, to age triggered stops
  FILE* q = fopen((out + "/idclock.txt").c_str(), "w"); u64 mx = 0; i64 ls = 0; for (long k = 0; k < n; k++) if (d[k].a == 'A' && !(d[k].fl & 32) && d[k].oid > mx) { mx = d[k].oid; if ((i64)d[k].te / SEC != ls) { ls = d[k].te / SEC; fprintf(q, "%ld %llu\n", (long)ls, (unsigned long long)mx); } } fclose(q);
  for (auto& x : chk) printf("%-30s %ld\n", x.first.c_str(), x.second);
  printf("rows %ld grid %zu aggressors %zu orders %zu fills %zu episodes %zu hits %zu bigs %zu\n", n, G.size(), T.size(), L.size(), F.size(), E.size(), H.size(), K.size());
}
