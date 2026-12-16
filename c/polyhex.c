/* Enumerate holeless free polyhexes of size N (Redelmeier's algorithm on the hexagonal grid, axial coordinates).
 * Output: one shape per line in the same canonical form as py/poly.py (canon + enc): the lexicographically
 * smallest normalized sorted cell list over the 12 symmetries, "x,y;x,y;...".
 * usage: polyhex N > results/polys/hex_nN.txt      (count on stderr)
 * build: gcc -O2 -o c/polyhex c/polyhex.c
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXN 20
static int N, W, OFF;
static int cq[MAXN], cr[MAXN];
static unsigned char *reached;
static long long nfixed = 0, nout = 0;
static const int DQ[6] = {1, -1, 0, 0, 1, -1}, DR[6] = {0, 0, 1, -1, -1, 1};

static int idx(int q, int r) { return r * W + (q + OFF); }

typedef struct { int x, y; } P;
static int cmpP(const void *a, const void *b) {
    const P *p = a, *q = b;
    return p->x != q->x ? p->x - q->x : p->y - q->y;
}

/* symmetry k in 0..11: rotate (x,y)->(-y,x+y) (k%6) times, after swapping (x,y)->(y,x) if k>=6 (as poly.SYMS) */
static void image(int k, P *out) {
    for (int i = 0; i < N; i++) {
        int x = cq[i], y = cr[i];
        if (k >= 6) { int t = x; x = y; y = t; }
        for (int j = 0; j < k % 6; j++) { int a = -y, b = x + y; x = a; y = b; }
        out[i].x = x; out[i].y = y;
    }
    int mx = out[0].x, my = out[0].y;
    for (int i = 1; i < N; i++) { if (out[i].x < mx) mx = out[i].x; if (out[i].y < my) my = out[i].y; }
    for (int i = 0; i < N; i++) { out[i].x -= mx; out[i].y -= my; }
    qsort(out, N, sizeof(P), cmpP);
}

static int lexcmp(const P *a, const P *b) {
    for (int i = 0; i < N; i++) {
        if (a[i].x != b[i].x) return a[i].x - b[i].x;
        if (a[i].y != b[i].y) return a[i].y - b[i].y;
    }
    return 0;
}

static int holeless(const P *s) {
    int x1 = 0, y1 = 0;
    for (int i = 0; i < N; i++) { if (s[i].x > x1) x1 = s[i].x; if (s[i].y > y1) y1 = s[i].y; }
    int bw = x1 + 3, bh = y1 + 3;  /* box [-1, x1+1] x [-1, y1+1] */
    static unsigned char g[(2 * MAXN + 4) * (2 * MAXN + 4)];
    static int st[(2 * MAXN + 4) * (2 * MAXN + 4)];
    memset(g, 0, bw * bh);
    for (int i = 0; i < N; i++) g[(s[i].y + 1) * bw + s[i].x + 1] = 1;
    int sp = 0, seen = 1;
    g[0] = 2; st[sp++] = 0;
    while (sp) {
        int c = st[--sp], x = c % bw, y = c / bw;
        for (int d = 0; d < 6; d++) {
            int nx = x + DQ[d], ny = y + DR[d];
            if (nx < 0 || ny < 0 || nx >= bw || ny >= bh) continue;
            int j = ny * bw + nx;
            if (g[j]) continue;
            g[j] = 2; st[sp++] = j; seen++;
        }
    }
    return seen + N == bw * bh;
}

static void process(void) {
    nfixed++;
    P id[MAXN], im[MAXN];
    image(0, id);
    for (int k = 1; k < 12; k++) {
        image(k, im);
        if (lexcmp(im, id) < 0) return;
    }
    /* id is canonical; it appears once per symmetry image that equals it, but Redelmeier yields each fixed
       placement once and all images equal to id are the same fixed placement, so this prints it once. */
    if (!holeless(id)) return;
    nout++;
    for (int i = 0; i < N; i++) printf(i ? ";%d,%d" : "%d,%d", id[i].x, id[i].y);
    putchar('\n');
}

static void rec(int *untried, int nu, int depth) {
    int buf[6 * MAXN + 8];
    while (nu > 0) {
        int c = untried[--nu];
        int q = c % W - OFF, r = c / W;
        cq[depth] = q; cr[depth] = r;
        if (depth + 1 == N) { process(); continue; }
        int nn = nu, added[6], na = 0;
        memcpy(buf, untried, nu * sizeof(int));
        for (int d = 0; d < 6; d++) {
            int nq = q + DQ[d], nr = r + DR[d];
            if (nr < 0 || (nr == 0 && nq < 0)) continue;
            int j = idx(nq, nr);
            if (reached[j]) continue;
            reached[j] = 1; added[na++] = j; buf[nn++] = j;
        }
        rec(buf, nn, depth + 1);
        for (int i = 0; i < na; i++) reached[added[i]] = 0;
    }
}

int main(int argc, char **argv) {
    N = argc > 1 ? atoi(argv[1]) : 6;
    if (N < 1 || N > MAXN) return 1;
    W = 2 * N + 4; OFF = N + 2;
    reached = calloc((size_t)W * (N + 2), 1);
    int start = idx(0, 0);
    reached[start] = 1;
    int u[1] = {start};
    rec(u, 1, 0);
    fprintf(stderr, "n=%d fixed=%lld free_holeless=%lld\n", N, nfixed, nout);
    return 0;
}
