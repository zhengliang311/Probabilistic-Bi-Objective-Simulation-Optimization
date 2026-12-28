"""Optional native value-only DP for offline A0.3b posterior draws."""
import ctypes
from functools import cache
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile

import numpy as np

from .pareto_dp_v8 import solve_robust_pareto_batch


_SOURCE = r"""
#include <math.h>
#include <stdlib.h>

typedef struct { double x, y, p; int witness; } Point;
typedef struct { double a, b; } Line;
typedef struct { double x, y, area; } Step;
typedef struct { Point last; double slope, value; } Path;

static inline int point_before(Point l, Point r) {
    if (l.x != r.x) return l.x < r.x;
    if (l.y != r.y) return l.y > r.y;
    return l.p > r.p;
}

static inline int line_before(Line l, Line r) {
    return l.a != r.a ? l.a < r.a : l.b > r.b;
}

/* Partition in place, processing the smaller half first so at most one
   range per bit of n is pending. Small ranges finish by insertion sort. */
#define DEFINE_SORT(name, T, before)                                      \
static inline void name(T *v, int n) {                                    \
    struct range { int lo, hi; } pending[32];                             \
    int top = 0, lo = 0, hi = n - 1;                                      \
    for (;;) {                                                            \
        while (hi - lo >= 16) {                                           \
            int i = lo, j = hi;                                           \
            T pivot = v[lo + (hi-lo)/2];                                  \
            while (i <= j) {                                              \
                while (before(v[i], pivot)) ++i;                          \
                while (before(pivot, v[j])) --j;                          \
                if (i <= j) {                                             \
                    T tmp = v[i]; v[i++] = v[j]; v[j--] = tmp;            \
                }                                                         \
            }                                                             \
            if (j - lo < hi - i) {                                        \
                pending[top++] = (struct range){i, hi}; hi = j;           \
            } else {                                                      \
                pending[top++] = (struct range){lo, j}; lo = i;           \
            }                                                             \
        }                                                                 \
        for (int i = lo+1; i <= hi; ++i) {                                \
            T t = v[i];                                                   \
            int j = i;                                                    \
            while (j > lo && before(t, v[j-1])) { v[j] = v[j-1]; --j; }  \
            v[j] = t;                                                     \
        }                                                                 \
        if (!top) break;                                                  \
        lo = pending[--top].lo; hi = pending[top].hi;                     \
    }                                                                     \
}

DEFINE_SORT(sort_points, Point, point_before)
DEFINE_SORT(sort_lines, Line, line_before)

static inline double slope(Point i, Point j, double qj) {
    return (i.y - j.y) * qj + (1. - i.y) * (i.p > j.p ? i.p : j.p);
}

/* At most one representative per x. Only append a strict improvement in y. */
static void append(Path *path, Point j, double c, double beta) {
    Point i = path->last;
    if (j.y >= i.y) return;
    path->value += path->slope * (j.x - i.x);
    path->slope = slope(i, j, (j.p - c) / beta);
    path->last = j;
}

static inline int near_tie(double lhs, double rhs) {
    return fabs(lhs-rhs) <= 1.e-12 * (fabs(lhs)+fabs(rhs)+1.e-30);
}

static inline int overtakes(Line x, Line y, double w) {
    double lhs = (y.a-x.a)*w, rhs = x.b-y.b;
    if (!near_tie(lhs, rhs)) return lhs >= rhs;
    return ((long double)y.a - x.a)*w >= (long double)x.b - y.b;
}

/* Slopes increase, so remove the middle line when x12 >= x23. */
static inline int redundant(Line x, Line y, Line z) {
    double lhs = (x.b-y.b)*(z.a-y.a), rhs = (y.b-z.b)*(y.a-x.a);
    if (!near_tie(lhs, rhs)) return lhs >= rhs;
    return ((long double)x.b - y.b) * ((long double)z.a - y.a) >=
           ((long double)y.b - z.b) * ((long double)y.a - x.a);
}

static int hull(Line *lines, int n, double width) {
    /* All queries lie in [0,width]. A line below the best intercept
       at both endpoints cannot improve the envelope anywhere inside. */
    int best = 0;
    for (int i = 1; i < n; ++i)
        if (lines[i].b > lines[best].b ||
            (lines[i].b == lines[best].b && lines[i].a > lines[best].a)) best = i;
    Line left = lines[best];
    lines[best] = lines[0];
    lines[0] = left;
    int count = 1;
    for (int i = 1; i < n; ++i)
        if (lines[i].a > left.a && overtakes(left, lines[i], width))
            lines[count++] = lines[i];
    sort_lines(lines+1, count-1);
    int h = 1;
    for (int i = 1; i < count; ++i) {
        Line z = lines[i];
        if (z.a == lines[h-1].a) continue;
        while (h >= 2 && redundant(lines[h-2], lines[h-1], z)) --h;
        lines[h++] = z;
    }
    return h;
}

static double draw(Point *pts, int m, double beta, Step *env, Line *lines, double *D, int *live) {
    if (!m) return 0.;
    sort_points(pts, m);
    double c = 1. - beta, best = 0., hv = 0.;
    Path paths[3] = {0};  /* snapshot witness, union envelope, high probability */
    for (int k = 0; k < 3; ++k) paths[k].last.y = 1.;
    int steps = 0;
    for (int i = 0; i < m;) {
        double x = pts[i].x;
        Point chosen[3] = {{.y = 1.}, {.y = 1.}, {.y = 1.}};
        do {
            Point j = pts[i++];
            double singleton = (1. - x) * (1. - j.y) * ((j.p - c) / beta);
            if (singleton > best) best = singleton;
            if (j.witness && j.y < chosen[0].y) chosen[0] = j;
            if (j.y < chosen[1].y) chosen[1] = j;
            if (j.p >= .90 && j.y < chosen[2].y) chosen[2] = j;
        } while (i < m && pts[i].x == x);
        if (chosen[1].y < paths[1].last.y) env[steps++] = (Step){x, chosen[1].y, hv};
        for (int k = 0; k < 3; ++k) append(paths+k, chosen[k], c, beta);
        hv += ((i < m ? pts[i].x : 1.) - x) * (1. - paths[1].last.y);
    }
    for (int k = 0; k < 3; ++k) {
        double value = paths[k].value + paths[k].slope * (1. - paths[k].last.x);
        if (value > best) best = value;
    }

    /* A path through j loses union area strictly southwest of j. Find
       the first step reaching y_j and integrate to x_j via prefix areas. */
    double slack = 1.e-12 * fmax(1., hv);
    double limit = hv - best + slack;
    int ma = 0, e = 0;
    for (int j = 0; j < m; ++j) {
        Point t = pts[j];
        while (e+1 < steps && env[e+1].x <= t.x) ++e;
        int lo = 0, hi = e;
        while (lo < hi) {
            int mid = (lo + hi) / 2;
            if (env[mid].y <= t.y) hi = mid;
            else lo = mid + 1;
        }
        double area = env[e].area + (t.x - env[e].x) * (1. - env[e].y);
        double lost = area - env[lo].area - (t.x - env[lo].x) * (1. - t.y);
        if (lost <= limit) pts[ma++] = t;
    }

    /* A path reaching j can gain at most the union of rectangles j..ma-1.
       Find the next greater height with a monotone stack. Equal x may
       enlarge this upper bound, but never contributes an edge. */
    double min_y = 1.;
    int top = 0;
    for (int j = ma-1; j >= 0; --j) {
        while (top && pts[live[top-1]].y >= pts[j].y) --top;
        int next = top ? live[top-1] : ma;
        double width = (next < ma ? pts[next].x : 1.) - pts[j].x;
        env[j].area = width * (1. - pts[j].y) + (next < ma ? env[next].area : 0.);
        live[top++] = j;
        env[j].y = j+1 < ma && pts[j+1].x == pts[j].x ? env[j+1].y : min_y;
        if (pts[j].y < min_y) min_y = pts[j].y;
    }
    /* D[k,i] is the best prefix ending with (live[i],k). Only vertices
       with a competitive incoming edge need a column or a sweep. */
    pts[ma] = (Point){1., -INFINITY, 0., 0};
    int used = 0;
    for (int j = 0; j < ma; ++j) {
        Point t = pts[j];
        double q = (t.p - c) / beta;
        double floor = best - env[j].area - slack;
        int n = 0;
        if (floor <= 0.) lines[n++] = (Line){(1. - t.y) * q, 0.};
        for (int i = 0; i < used; ++i) {
            double b = D[j*ma+i];
            if (b >= floor) lines[n++] = (Line){slope(pts[live[i]], t, q), b};
        }
        if (!n) continue;
        int sweep = n > 16 && env[j].y < t.y && t.x < 1., ptr = 0;
        if (sweep) n = hull(lines, n, 1.-t.x);
        for (int k = j+1; k <= ma; ++k) {
            double w = pts[k].x - t.x;
            if (w <= 0. || pts[k].y >= t.y) {
                D[k*ma+used] = -INFINITY;
                continue;
            }
            double value;
            if (sweep) {
                while (ptr+1 < n && overtakes(lines[ptr], lines[ptr+1], w)) ++ptr;
                value = lines[ptr].a * w + lines[ptr].b;
            } else {
                value = 0.;
                for (int i = 0; i < n; ++i) {
                    double candidate = lines[i].a * w + lines[i].b;
                    if (candidate > value) value = candidate;
                }
            }
            D[k*ma+used] = value;
        }
        if (D[ma*ma+used] > best) best = D[ma*ma+used];
        live[used++] = j;
    }
    return best;
}

int batch(int samples, int n, const double *f, const double *p,
          const unsigned char *witness, double beta, double *out) {
    Point *pts = malloc((n+1)*sizeof(Point));
    Line *lines = malloc((n+1)*sizeof(Line));
    Step *env = malloc((n+1)*sizeof(Step));
    int *live = malloc((n+1)*sizeof(int));
    double *D = malloc((size_t)(n+1)*(n+1)*sizeof(double));
    int ok = pts && lines && env && live && D;
    for (int s = 0; ok && s < samples; ++s, f += 2*n, p += n) {
        int m = 0;
        for (int i = 0; i < n; ++i)
            if (p[i] >= 1.-beta && f[2*i] < 1. && f[2*i+1] < 1.)
                pts[m++] = (Point){f[2*i], f[2*i+1], p[i], witness[i]};
        out[s] = draw(pts, m, beta, env, lines, D, live);
    }
    free(pts); free(lines); free(env); free(live); free(D);
    return ok;
}
"""


@cache
def _load():
    gcc = shutil.which("gcc")
    if gcc is None:
        return None
    # Native instructions are node-specific even with a shared Slurm TMPDIR.
    root = Path(tempfile.gettempdir()) / ("hetkg-v8-" + socket.gethostname())
    root.mkdir(exist_ok=True)
    key = hashlib.sha256(_SOURCE.encode()).hexdigest()
    lib = root / (key + (".dll" if os.name == "nt" else ".so"))
    with (root / (key + ".lock")).open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        if not lib.exists():
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                target = Path(tmp) / lib.name
                # MinGW DLLs already use position-independent code.
                flags = ["-O3", "-march=native", "-ffp-contract=off", "-shared"]
                if os.name != "nt":
                    flags.append("-fPIC")
                subprocess.run([gcc, *flags, "-x", "c", "-", "-o", str(target), "-lm"],
                               input=_SOURCE.encode(), check=True)
                os.replace(target, lib)
    batch = ctypes.CDLL(str(lib)).batch
    doubles = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    mask = np.ctypeslib.ndpointer(np.uint8, flags="C_CONTIGUOUS")
    batch.argtypes = [ctypes.c_int, ctypes.c_int, doubles, doubles, mask, ctypes.c_double, doubles]
    batch.restype = ctypes.c_int
    return batch


def solve_batch(f_norm, p, witness_ids, beta_risk=.25):
    batch = _load()
    if batch is None:
        return solve_robust_pareto_batch(f_norm, p, beta_risk)
    p = np.ascontiguousarray(p, dtype=np.float64)
    f = np.ascontiguousarray(f_norm, dtype=np.float64)
    samples, n = p.shape
    if f.shape != (samples, n, 2):
        raise ValueError("Expected objectives (S,N,2) and probabilities (S,N)")
    mask = np.zeros(n, dtype=np.uint8)
    mask[np.asarray(witness_ids, dtype=np.intp)] = 1
    out = np.empty(samples)
    if not batch(samples, n, f, p, mask, beta_risk, out):
        raise MemoryError("Unable to allocate offline DP workspace")
    return out
