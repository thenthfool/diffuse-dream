/* One pass of the level dreamer for the browser: the same sums as dreamer.js, several at a time.
   clang --target=wasm32 -O3 -msimd128 -ffast-math -nostdlib -c dreamer.c -o dreamer.o; python3 wasm.py dreamer.o dreamer.wasm */
#define T 129
#define K 14
#define PATCH 16
#define SEE 7
#define TURN(a, c, s, n) for (int i = 0; i < (n); i++) { float e = (a)[i], f = (a)[(n) + i]; (a)[i] = e * (c)[i] - f * (s)[i]; (a)[(n) + i] = e * (s)[i] + f * (c)[i]; }

static inline float power(float x) {                      /* e to the x, for x up to 0 */
  x = x < -80.f ? -80.f : x; float y = x * 1.44269504f, f = __builtin_floorf(y), r = y - f;
  float p = 1.f + r * (.69314718f + r * (.24022651f + r * (.05550411f + r * (.00961813f + r * .00133336f + r * r * .00015469f))));
  union { int i; float f; } u; u.i = ((int)f + 127) << 23; return p * u.f;
}
static inline void rms(const float *restrict x, int n, const float *restrict w, float *restrict out) {
  float s = 0; for (int i = 0; i < n; i++) s += x[i] * x[i];
  s = 1.f / __builtin_sqrtf(s / n + 1e-5f); for (int i = 0; i < n; i++) out[i] = x[i] * s * w[i];
}
static inline float dot(const float *restrict a, const float *restrict b, int n) { float s = 0; for (int i = 0; i < n; i++) s += a[i] * b[i]; return s; }
static inline void times(const float *restrict W, int rows, int cols, const float *restrict x, float *restrict out) { for (int r = 0; r < rows; r++) out[r] = dot(W + r * cols, x, cols); }

static inline float silu(float z) { float s = z < 0 ? power(z) : power(-z); return z * (z < 0 ? s / (1.f + s) : 1.f / (1.f + s)); }
/* w: read, place, see, its bias, think, its bias, up, then for each layer n1 qkv qn kn proj n2 w12 w3, then norm, down, write, its bias. m: working memory */
void pass(int C, int E, int layers, int heads, const unsigned char *x, float *const *w, const float *cs, const float *sn, float *restrict m, float *restrict out) {
  const int D = C / heads, half = D / 2, F = ((C * 8 / 3 + 7) >> 3) * 8; const float scale = 1.f / __builtin_sqrtf((float)D);
  float *h = m, *q = h + T * C, *k = q + T * C, *v = k + T * C, *n = v + T * C, *a = n + C, *g = a + 3 * C, *p = g + 2 * F, *y = p + T + 7, *near = y + C, *e = near + T * PATCH * E, *z = e + PATCH * E;
  const int rows = x[0] == 11 ? 16 : 32, cols = (T - 1) * PATCH / rows; const unsigned char *page = x + PATCH;
  const float *read = w[0], *place = w[1] + (x[0] - 11) * T * C; float *const *l = w + 7;
  for (int i = 0; i < PATCH * E; i++) near[i] = 0;
  for (int c = 0; c < cols; c++) for (int r = 0; r < rows; r++) {                    /* what is around this tile */
    float *o = near + (PATCH + c * rows + r) * E; for (int i = 0; i < E; i++) z[i] = w[3][i];
    for (int a = 0; a < SEE; a++) for (int b = 0; b < SEE; b++) { const int q = c + a - 3, d = r + b - 3; if (q < 0 || d < 0 || q >= cols || d >= rows) continue; const float *v = w[2] + ((a * SEE + b) * (K + 1) + page[q * rows + d]) * E; for (int i = 0; i < E; i++) z[i] += v[i]; }
    for (int i = 0; i < E; i++) z[i] = silu(z[i]);
    times(w[4], E, E, z, o); for (int i = 0; i < E; i++) o[i] = silu(o[i] + w[5][i]);
  }
  for (int t = 0; t < T; t++) { float *o = h + t * C; times(w[6], C, PATCH * E, near + t * PATCH * E, o); for (int c = 0; c < C; c++) o[c] += place[t * C + c];
    for (int i = 0; i < PATCH; i++) { const float *e = read + (i * (K + 1) + x[t * PATCH + i]) * C; for (int c = 0; c < C; c++) o[c] += e[c]; } }
  for (int layer = 0; layer < layers; layer++, l += 8) {
    for (int t = 0; t < T; t++) {
      rms(h + t * C, C, l[0], n); times(l[1], 3 * C, C, n, a);
      for (int j = 0; j < heads; j++) { float *qq = q + t * C + j * D, *kk = k + t * C + j * D; rms(a + j * D, D, l[2], qq); rms(a + C + j * D, D, l[3], kk); TURN(qq, cs + t * half, sn + t * half, half) TURN(kk, cs + t * half, sn + t * half, half) }
      for (int c = 0; c < C; c++) v[t * C + c] = a[2 * C + c];
    }
    for (int t = 0; t < T; t++) {
      for (int c = 0; c < C; c++) y[c] = 0;
      for (int j = 0; j < heads; j++) {
        float top = -1e9f, sum = 0; const float *qq = q + t * C + j * D;
        for (int i = 0; i < T; i++) { p[i] = scale * dot(qq, k + i * C + j * D, D); top = p[i] > top ? p[i] : top; }
        for (int i = 0; i < T; i++) { p[i] = power(p[i] - top); sum += p[i]; }
        sum = 1.f / sum; float *o = y + j * D;
        for (int i = 0; i < T; i++) { const float f = p[i] * sum, *vv = v + i * C + j * D; for (int c = 0; c < D; c++) o[c] += f * vv[c]; }
      }
      times(l[4], C, C, y, n); for (int c = 0; c < C; c++) h[t * C + c] += n[c];
    }
    for (int t = 0; t < T; t++) {
      rms(h + t * C, C, l[5], n); times(l[6], 2 * F, C, n, g);
      for (int i = 0; i < F; i++) g[i] = silu(g[i]) * g[F + i];
      times(l[7], C, F, g, n); for (int c = 0; c < C; c++) h[t * C + c] += n[c];
    }
  }
  for (int t = 0; t < T; t++) {
    rms(h + t * C, C, l[0], n); times(l[1], PATCH * E, C, n, e);
    for (int i = 0; i < PATCH; i++) { const float *a = near + (t * PATCH + i) * E; float *o = out + (t * PATCH + i) * K; for (int j = 0; j < E; j++) z[j] = silu(e[i * E + j] + a[j]); times(l[2], K, E, z, o); for (int j = 0; j < K; j++) o[j] += l[3][j]; }
  }
}
