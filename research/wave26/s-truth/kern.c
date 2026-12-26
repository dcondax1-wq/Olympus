/* One trade in direction space on 5m bars (market entry): the common core of second_ema.simulate, second_sr._walk and second_md.sim_one.
   returns the exit offset; *px = exit price, *kind = 0 stop 1 breakeven 2 target 3 flat 4 cut */
int walk(const double *O, const double *H, const double *L, const double *C, int nb, double e, double stop, double risk, double tgt,
         int has_be, double be_r, double beo, int tc, double tick, double *px, int *kind) {
  double sp = stop, mfe = 0; int moved = 0, cut = 0;
  for (int k = 0; k < nb; k++) {
    if (cut) { *px = O[k] - tick; *kind = 4; return k; }
    if (L[k] <= sp) { *px = ((k > 0 && O[k] < sp) ? O[k] : sp) - tick; *kind = moved; return k; }
    if (H[k] >= tgt) { *px = (k > 0 && O[k] > tgt) ? O[k] : tgt; *kind = 2; return k; }
    if (H[k] - e > mfe) mfe = H[k] - e;
    if (k == nb - 1) { *px = C[k] - tick; *kind = 3; return k; }
    if (tc && k == 2 && !moved && mfe < 0.5 * risk && C[k] < e - 0.3 * risk) cut = 1;
    if (has_be && !moved && H[k] >= e + be_r * risk) { sp = e + beo; moved = 1; }
  }
  return -1;
}
