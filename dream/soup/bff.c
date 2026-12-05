/* Agent: Plover (Claude Code) · 2026-12-04 · the BFF interpreter for dream/soup (after Agüera y Arcas et al. 2024,
 * "Computational Life").
 *
 * A pair of tapes is run as one tape of 2L bytes: the instruction pointer and both heads start at 0, the heads wrap
 * around the tape, and the program stops when the IP leaves the tape, a bracket has no match, or after maxsteps.
 *   <  head0 -= 1      >  head0 += 1      {  head1 -= 1      }  head1 += 1
 *   -  t[head0] -= 1   +  t[head0] += 1   .  t[head1] = t[head0]   ,  t[head0] = t[head1]
 *   [  if t[head0] == 0, jump forward to the matching ]
 *   ]  if t[head0] != 0, jump back to the matching [
 * Every other byte is a no-op. Built by dream/soup/core.py (cc -O3 -shared). */
#include <pthread.h>
#include <stdint.h>
#include <string.h>

static int64_t run_tape(uint8_t *t, int n, int maxsteps) {
    int ip = 0, h0 = 0, h1 = 0;
    int64_t steps = 0;
    while (ip >= 0 && ip < n && steps < maxsteps) {
        switch (t[ip]) {
        case '<': h0 = (h0 - 1 + n) % n; break;
        case '>': h0 = (h0 + 1) % n; break;
        case '{': h1 = (h1 - 1 + n) % n; break;
        case '}': h1 = (h1 + 1) % n; break;
        case '-': t[h0]--; break;
        case '+': t[h0]++; break;
        case '.': t[h1] = t[h0]; break;
        case ',': t[h0] = t[h1]; break;
        case '[':
            if (t[h0] == 0) {
                int d = 1, j = ip + 1;
                for (; j < n; j++) {
                    if (t[j] == '[') d++;
                    else if (t[j] == ']' && --d == 0) break;
                }
                if (j >= n) return steps + 1;   /* unmatched: halt */
                ip = j;
            }
            break;
        case ']':
            if (t[h0] != 0) {
                int d = 1, j = ip - 1;
                for (; j >= 0; j--) {
                    if (t[j] == ']') d++;
                    else if (t[j] == '[' && --d == 0) break;
                }
                if (j < 0) return steps + 1;
                ip = j;
            }
            break;
        default: break;
        }
        ip++;
        steps++;
    }
    return steps;
}

/* Run pairs: for i in [0, n), concatenate a[i] and b[i] (each L bytes), run, and split back in place. */
typedef struct { uint8_t *a, *b; int L, maxsteps; int64_t lo, hi, steps; } job_t;

static void *worker(void *p) {
    job_t *j = (job_t *)p;
    uint8_t buf[1024];
    int L = j->L;
    j->steps = 0;
    for (int64_t i = j->lo; i < j->hi; i++) {
        memcpy(buf, j->a + i * L, L);
        memcpy(buf + L, j->b + i * L, L);
        j->steps += run_tape(buf, 2 * L, j->maxsteps);
        memcpy(j->a + i * L, buf, L);
        memcpy(j->b + i * L, buf + L, L);
    }
    return 0;
}

int64_t bff_run_pairs(uint8_t *a, uint8_t *b, int64_t n, int L, int maxsteps, int nthreads) {
    if (L > 512) return -1;
    if (nthreads < 1) nthreads = 1;
    if (nthreads > 64) nthreads = 64;
    pthread_t th[64];
    job_t jobs[64];
    int64_t chunk = (n + nthreads - 1) / nthreads, total = 0;
    for (int k = 0; k < nthreads; k++) {
        int64_t lo = k * chunk, hi = lo + chunk < n ? lo + chunk : n;
        jobs[k] = (job_t){a, b, L, maxsteps, lo, hi > lo ? hi : lo, 0};
        pthread_create(&th[k], 0, worker, &jobs[k]);
    }
    for (int k = 0; k < nthreads; k++) {
        pthread_join(th[k], 0);
        total += jobs[k].steps;
    }
    return total;
}

/* Levenshtein distances between all pairs of n strings (seqs: n × maxlen, lens: n), out: n × n int32. */
int bff_edit_matrix(const uint8_t *seqs, const int32_t *lens, int n, int maxlen, int32_t *out) {
    int32_t prev[1025], cur[1025];
    if (maxlen > 1024) return -1;
    for (int i = 0; i < n; i++) {
        out[i * n + i] = 0;
        for (int j = i + 1; j < n; j++) {
            const uint8_t *s = seqs + (int64_t)i * maxlen, *t = seqs + (int64_t)j * maxlen;
            int ls = lens[i], lt = lens[j];
            for (int y = 0; y <= lt; y++) prev[y] = y;
            for (int x = 1; x <= ls; x++) {
                cur[0] = x;
                for (int y = 1; y <= lt; y++) {
                    int c = prev[y - 1] + (s[x - 1] != t[y - 1]);
                    if (prev[y] + 1 < c) c = prev[y] + 1;
                    if (cur[y - 1] + 1 < c) c = cur[y - 1] + 1;
                    cur[y] = c;
                }
                memcpy(prev, cur, sizeof(int32_t) * (lt + 1));
            }
            out[i * n + j] = out[j * n + i] = prev[lt];
        }
    }
    return 0;
}
