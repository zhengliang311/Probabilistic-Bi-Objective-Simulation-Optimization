"""Offline, value-only native batch solvers for frozen archive studies."""

import ctypes
from functools import cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np

from .coverage_dp import solve_coverage_all_deletions, solve_neutral_l2


_SOURCE = r"""
typedef struct { double x, y, p; } Site;

static inline int before(Site a, Site b) {
    return a.x < b.x && a.y > b.y;
}

static inline int earlier(Site a, Site b) {
    if (a.x != b.x) return a.x < b.x;
    if (a.y != b.y) return a.y > b.y;
    return a.p > b.p;
}

/* Rows in reverse order, columns in increasing order. Both children
   of every strict pivot are then available. */
static double coverage(const Site *s, const double *q, int end, double *d) {
    const int stride = end + 1;
    for (int a = end - 1; a >= 0; --a) {
        double *row = d + a * stride;
        for (int b = a + 1; b <= end; ++b) {
            if (!before(s[a], s[b])) continue;
            double best = 0.;
            for (int k = a + 1; k < b; ++k) {
                if (!before(s[a], s[k]) || !before(s[k], s[b])) continue;
                double w = q[k] * (s[b].x - s[k].x) * (s[a].y - s[k].y);
                double v = row[k] + w + d[k * stride + b];
                if (v > best) best = v;
            }
            row[b] = best;
        }
    }
    return d[end];
}

/* List every legal predecessor of j and evaluate every strict triple.
   The two witness densities on the overlap are both neutral prices. */
static double neutral(const Site *s, const double *q, int end, double *d,
                      double *slopes, double *intercepts) {
    const int stride = end + 1;
    double optimum = 0.;
    for (int j = 1; j < end; ++j) {
        int count = 0;
        for (int i = 0; i < j; ++i) {
            if (!before(s[i], s[j])) continue;
            double overlap = q[i] > q[j] ? q[i] : q[j];
            slopes[count] = (s[i].y - s[j].y) * q[j] + (1. - s[i].y) * overlap;
            intercepts[count++] = i ? d[i * stride + j] : 0.;
        }
        for (int k = j + 1; k <= end; ++k) {
            if (!before(s[j], s[k])) continue;
            double width = s[k].x - s[j].x, best = 0.;
            for (int t = 0; t < count; ++t) {
                double v = intercepts[t] + width * slopes[t];
                if (v > best) best = v;
            }
            d[j * stride + k] = best;
            if (k == end && best > optimum) optimum = best;
        }
    }
    return optimum;
}

void batch(int samples, int n, const double *f, const double *p,
           double beta, int two_cover, double *out, Site *s, double *work) {
    double c = 1. - beta;
    double *q = work, *slopes = q + n + 2, *intercepts = slopes + n + 2;
    double *d = intercepts + n + 2;
    s[0] = (Site){-__builtin_inf(), 1., 0.};
    q[0] = 0.;
    for (int r = 0; r < samples; ++r, f += 2*n, p += n) {
        int end = 1;
        for (int i = 0; i < n; ++i) {
            if (!(p[i] >= c && f[2*i] < 1. && f[2*i+1] < 1.)) continue;
            Site t = {f[2*i], f[2*i+1], p[i]};
            int j = end++;
            /* Stable insertion keeps input order on full ties. */
            while (j > 1 && earlier(t, s[j-1])) { s[j] = s[j-1]; --j; }
            s[j] = t;
        }
        s[end] = (Site){1., -__builtin_inf(), 0.};
        for (int j = 1; j < end; ++j) q[j] = (s[j].p - c) / beta;
        out[r] = two_cover ? neutral(s, q, end, d, slopes, intercepts)
                           : coverage(s, q, end, d);
    }
}
"""


@cache
def _load():
    compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
    if compiler is None:
        return None
    # Compile once per source revision outside the source tree.
    src = Path(__file__).resolve()
    cache_dir = Path(tempfile.gettempdir()) / "s_hetmoo_cov"
    cache_dir.mkdir(exist_ok=True)
    suffix = ".dll" if os.name == "nt" else ".so"
    lib = cache_dir / f"coverage-{src.stat().st_mtime_ns}{suffix}"
    if not lib.exists():
        flags = ["-O3", "-ffp-contract=off", "-shared"]
        if os.name != "nt":
            flags.append("-fPIC")
        with tempfile.TemporaryDirectory(dir=cache_dir) as tmp:
            target = Path(tmp) / lib.name
            subprocess.run([compiler, *flags, "-x", "c", "-", "-o", str(target)],
                           check=True, input=_SOURCE.encode(),
                           env=dict(os.environ, TEMP=tmp, TMP=tmp, TMPDIR=tmp))
            os.replace(target, lib)
    batch = ctypes.CDLL(str(lib)).batch
    doubles = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    batch.argtypes = [ctypes.c_int, ctypes.c_int, doubles, doubles, ctypes.c_double,
                      ctypes.c_int, doubles, doubles, doubles]
    batch.restype = None
    return batch


def _solve(f_batch, p_batch, beta_risk, two_cover):
    f = np.ascontiguousarray(f_batch, dtype=np.float64)
    p = np.ascontiguousarray(p_batch, dtype=np.float64)
    if p.ndim != 2 or f.shape != p.shape + (2,):
        raise ValueError("Expected objectives (B,N,2) and probabilities (B,N)")
    beta = float(beta_risk)
    if not np.isfinite(beta) or not 0. < beta <= 1.:
        raise ValueError("beta_risk must lie in (0, 1]")
    samples, n = p.shape
    if not samples or not n:
        return np.zeros(samples)
    batch = _load()
    if batch is None:
        solver = solve_neutral_l2 if two_cover else solve_coverage_all_deletions
        return np.array([solver(x, z, beta).value for x, z in zip(f, p)])
    out = np.empty(samples)
    sites = np.empty((n + 2, 3))
    work = np.empty((n + 2) * (n + 5))
    batch(samples, n, f, p, beta, two_cover, out, sites, work)
    return out


def solve_batch_coverage_w(f_batch, p_batch, beta_risk=0.25):
    """Exact optimal sharp all-cover values for independent archive draws."""
    return _solve(f_batch, p_batch, beta_risk, False)


def solve_batch_neutral_l2(f_batch, p_batch, beta_risk=0.25):
    """Exact optimal neutral two-cover values for independent archive draws."""
    return _solve(f_batch, p_batch, beta_risk, True)
