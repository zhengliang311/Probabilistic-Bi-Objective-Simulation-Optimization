"""Variance nomination, fresh-contrast fits and prequential event forecasts."""
from copy import copy
from functools import lru_cache

import numpy as np
from scipy.fft import dct
from scipy.linalg import qr
from scipy.special import gammaincc, gammainccinv, log_ndtr, ndtr, ndtri, polygamma, softmax
from .mean_proposals import _matern

CUTS = (.25, .5, .75)
GH, GW = np.polynomial.hermite.hermgauss(64)
GH, GW = GH * np.sqrt(2), GW / GW.sum()
ANCHORS = (np.arange(1, 13)[:, None] * [1, 3, 5, 7] % 13) / 13

def score_info(P, a, d, v, S, n):
    s = .5 * (S / v - (n - 1) + d * (a*a - P.diagonal()))
    return s, .5 * (np.diag(n - 1) + np.outer(d, d) * P**2)

def nominate(U, s, I, r=4, Z=None):
    """Uniform-box dictionary. Affine standardization cancels after projection."""
    if Z is None:
        Z = np.ones((len(U), 1))
    H = np.hstack([U, (U - .5)**2, *(U > cut for cut in CUTS)])
    Q = Z.T @ I
    H -= Z @ np.linalg.pinv(Q @ Z) @ (Q @ H)
    den = (H * (I @ H)).sum(0)
    score = np.divide((s @ H)**2, den, out=np.zeros_like(den), where=den > 1e-12)
    # A repeated cut on the same axis has exactly the same score.
    rank = score.reshape(-1, U.shape[1]).max(0)
    axes = np.argsort(-rank, kind="stable")
    return axes[rank[axes] > 1e-14][:r]

def contrast(theta, X, k, T, cells=0, root=1.):
    """Log-scale likelihood, two root pseudodegrees per cell, unit smooth ridge."""
    eta, a, b = X @ theta, theta[:cells], theta[cells:]
    t, m = T * np.exp(-eta), root * np.exp(-a)
    value = .5 * (k @ eta + t.sum() + b @ b) + (a + m).sum()
    grad = .5 * X.T @ (k - t) + np.r_[1 - m, b]
    H = .5 * (X.T * t) @ X + np.diag(np.r_[m, np.ones(len(b))])
    return value, grad, H

def _newton(fn, x):
    for _ in range(50):
        value, g, H = fn(x)
        step = np.linalg.solve(H, g)
        if g @ step <= 1e-13 * max(1., abs(value)):
            return x, np.linalg.inv(H)
        for _ in range(40):
            if fn(x - step)[0] <= value - .25 * (g @ step):
                break
            step *= .5
        else:
            raise ArithmeticError("No descent in damped Newton step")
        x = x - step
    raise ArithmeticError("Newton iteration did not converge")

def _leaf(U, tree):
    leaf = np.ones(len(U), int)
    for node, (axis, cut) in tree.items():
        mask = leaf == node
        leaf[mask] = 2 * node + (U[mask, axis] > cut)
    return leaf

def _center(T, K, root):
    u = np.maximum(T / np.maximum(K, 1), 1e-12)
    return np.where(K > 0, 2/(1/root + 1/u), root)

def _propose(U, ids, k, t, tree, axes, root):
    leaf = _leaf(U, tree)
    def fit(q):
        T, K = t[q].sum(), k[q].sum()
        return (T + 2*_center(T, K, root))/(K+2)
    gain, best = 0., None
    for node in np.unique(leaf[leaf < 4]):
        at = leaf == node
        if k[at].sum() < 12:
            continue
        parent = fit(at)
        for axis in axes:
            for cut in CUTS:
                right = U[:, axis] > cut
                sides = [at & ~right, at & right]
                if any(k[q].sum() < 6 or len(np.unique(ids[q])) < 2 for q in sides):
                    continue
                v = [fit(q) for q in sides]
                improvement = sum(k[q].sum()*np.log(parent/w) + t[q].sum()*(1/parent - 1/w)
                                  for q, w in zip(sides, v))
                if improvement > gain:
                    gain, best = improvement, (len(ids), node, axis, cut, np.array(v))
    return best

@lru_cache
def _quantiles(order):
    x, w = np.polynomial.legendre.leggauss(order)
    return (.5*(x + 1)).clip(1e-15, 1-1e-15), .5*w

def ig_nodes(a, b, order=32):
    p, w = _quantiles(order)
    return b[:, None] / gammainccinv(a[:, None], p), w


class _Channel:
    def __init__(self, U, k, t, tree, axes, route, root, old):
        self.tree, self.axes = tree.copy(), axes
        leaf = _leaf(U, tree)
        self.labels = np.unique(leaf) if len(leaf) else np.array([1])
        cells = len(self.labels)
        X = np.eye(cells)[self.index(U)]
        K, T = X.T @ k, X.T @ t
        root = _center(T, K, root)
        initial = np.log((T + 2*root) / (K + 2))
        if route == "A" or not len(k):
            self.a, self.b = 1 + (K + 2)/2, (T + 2*root)/2
            self.nodes, self.w = ig_nodes(self.a, self.b)
            self.theta, self.cov = initial, np.diag(polygamma(1, self.a))
            return
        psi = self.smooth(U)
        self.center, self.keep = np.zeros((cells, psi.shape[1])), slice(None)
        if route == "C" and psi.size:
            self.center = (X.T * k) @ psi / K[:, None]
            psi -= X @ self.center
            _, R, idx = qr(psi, mode="economic", pivoting=True)
            self.keep = idx[:np.sum(abs(R.diagonal()) > 1e-10)]
            psi = psi[:, self.keep]
        X = np.hstack([X, psi])
        init = np.r_[initial, np.zeros(psi.shape[1])]
        if old is not None and len(old.theta) == len(init) and np.array_equal(axes, old.axes):
            # A first positive contrast can change the pooled scale by orders of magnitude.
            if contrast(old.theta, X, k, t, cells, root)[0] < contrast(init, X, k, t, cells, root)[0]:
                init = old.theta
        self.theta, self.cov = _newton(lambda x: contrast(x, X, k, t, cells, root), init)

    def index(self, U):
        return np.searchsorted(self.labels, _leaf(U, self.tree))

    def smooth(self, U):
        x = U[:, self.axes]
        if not x.size:
            return np.empty((len(U), 0))
        return np.hstack([x, _matern(x, ANCHORS[:, :x.shape[1]], .5*np.sqrt(x.shape[1]))])

    def design(self, U):
        X = np.eye(len(self.labels))[self.index(U)]
        if len(self.theta) == X.shape[1]:
            return X
        return np.hstack([X, (self.smooth(U) - X @ self.center)[:, self.keep]])


class Variance:
    def __init__(self, prob, route="A", homoscedastic=False, no_cross_site_var_update=False):
        self.profile = prob.domain_type == "profile"
        self.route = "A" if homoscedastic else route
        self.hom, self.local_only = homoscedastic, no_cross_site_var_update
        self.axes = [np.empty(0, int) for _ in range(3)]
        self.nominated = self.axes.copy()
        self.trees, self.pending, self.channels = [{}, {}, {}], [None]*3, [None]*3
        self.n_splits_accepted, self.tests = 0, np.zeros(3, int)

    def _map(self, U):
        if self.profile:
            return np.column_stack([U, .5 + dct(U-.5, norm="ortho")[:, :9]/np.sqrt(U.shape[1])])
        return U

    def _screen(self, o, U, ids, k, t, root, refresh):
        tree, test = self.trees[o], self.pending[o]
        if test is not None and k[test[0]:].sum() >= 16:
            start, node, ax, cut, child = test
            idx = start + np.flatnonzero(_leaf(U[start:], tree) == node)
            if k[idx].sum() < 16:
                return
            idx = idx[:1 + np.searchsorted(k[idx].cumsum(), 16)]
            side = (U[idx, ax] > cut).astype(int)
            v, null = child[side], t[idx].sum()/k[idx].sum()
            gain = k[idx] @ np.log(null/v) + t[idx] @ (1/null - 1/v) if null > 0 else -np.inf
            self.tests[o] += 1
            j = int(self.tests[o])
            if len(np.unique(side)) == 2 and gain > 2*np.log(3*j*(j+1)/.05):
                tree[node] = ax, cut
                self.n_splits_accepted += 1
            self.pending[o] = None
        if refresh and self.pending[o] is None:
            axes = list(dict.fromkeys([*self.axes[o], *self.nominated[o]]))
            self.pending[o] = _propose(U, ids, k, t, tree, axes, root)

    def _nominate(self, o, U, s, I):
        old = self.channels[o]
        # Cell indicators span the intercept. Remove aliases on the screening sites.
        if old is None:
            leaf = _leaf(U, self.trees[o])
            Z = (leaf[:, None] == np.unique(leaf)).astype(float)
        else:
            Z = old.design(U)
        Q, R, _ = qr(Z, mode="economic", pivoting=True)
        Z = Q[:, abs(R.diagonal()) > 1e-10]
        new = self.nominated[o] = nominate(U, s, I, Z=Z)
        splits = [axis for axis, _ in self.trees[o].values()]
        active = list(dict.fromkeys(splits + (self.axes[o].tolist() if self.route != "A" else [])))
        # Keep accepted splits and allow one smooth incumbent to be replaced per refresh.
        replacements = [j for j in new if j not in active]
        self.axes[o] = np.array((active[:3] + replacements if replacements else active)[:4], int)

    @property
    def shared(self):
        return self.clean or self

    def _totals(self, n, ids, k, t):
        self.K, self.T = np.zeros(n+1), np.zeros((n+1, 3))
        np.add.at(self.K, ids, k)
        np.add.at(self.T, ids, t)

    def fit(self, archive, model, refresh, screen_archive=None):
        blocks = archive.blocks
        ids = np.array([b[0] for b in blocks], int)
        k = np.array([b[1] for b in blocks], float)
        t = np.array([b[2] for b in blocks]).reshape(-1, 3)
        self._totals(len(archive.n), ids, k, t)
        source, self.clean = archive, None
        if self.local_only:
            keep = np.array([not b[5] for b in blocks], bool)
            ids, k, t = ids[keep], k[keep], t[keep]
            source = screen_archive if not keep.all() else archive
        U = self._map(archive.u[ids])
        self.zero = archive.declared_det | ((len(k) >= 4) & (t.max(0, initial=0.) <= 1e-18)
                                            & (source.S.max(0, initial=0.) <= 1e-18))
        self.T[:, self.zero] = 0.
        if len(k) < len(blocks):
            # Same fitted channels, clean local totals indexed in the full archive.
            self.clean = copy(self)
            self.clean._totals(len(archive.n), ids, k, t)
            self.clean.T[:, self.zero] = 0.
        # No contrasts (including ZeroRep): one common unit-mean IG(2,1) prior.
        root = np.maximum(t.sum(0)/k.sum(), 1e-12) if len(k) else np.ones(3)
        for o in range(3):
            if refresh and model is not None and not self.zero[o]:
                s, I = score_info(model.P[o], model.a[:, o], model.d[:, o],
                                  model.v[:, o], source.S[:, o], source.n)
                self._nominate(o, self._map(source.u), s, I)
            if self.route != "B" and not self.hom and not self.zero[o]:
                self._screen(o, U, ids, k, t[:, o], root[o], refresh)
            self.channels[o] = _Channel(U, k, t[:, o], self.trees[o], self.axes[o],
                                        self.route, root[o], self.channels[o])
        return self

    def predict(self, U, ids=None):
        U = self._map(U)
        eta = np.column_stack([c.design(U) @ c.theta for c in self.channels])
        v = np.exp(np.clip(eta, np.log(1e-12), np.log(1e12)))
        v[:, self.zero] = 0.
        return v if ids is None else (self.T[ids] + 16*v)/(self.K[ids, None] + 16)

    def log_cov(self, U, ids=None):
        c = self.channels[2]
        X = c.design(self._map(U))
        if self.zero[2]:
            return np.zeros((len(U), len(U)))
        if ids is not None:
            X /= (1 + self.T[ids, 2] / (16*np.exp(X @ c.theta)))[:, None]
        return X @ c.cov @ X.T

    def quadrature(self, U, ids=None):
        U, c = self._map(U), self.channels[2]
        ids = np.full(len(U), -1) if ids is None else ids
        offset, scale = self.T[ids, 2, None]/(self.K[ids, None]+16), 16/(self.K[ids, None]+16)
        if self.zero[2]:
            return offset, np.ones(1)
        if hasattr(c, "nodes"):
            i = c.index(U)
            return offset + scale*c.nodes[i], c.w, None, (c.a[i, None], c.b[i, None], offset, scale)
        X = c.design(U)
        sd = np.sqrt(np.maximum(0., (X @ c.cov * X).sum(1)))[:, None]
        loc = (X @ c.theta)[:, None] + np.log(scale)
        return offset + np.exp(loc + sd*GH), GW, (loc, sd, offset)

def gaussian(tau, alpha, mu, sd, V, w, lognormal=None, ig=None):
    def cdf(g, scale):
        return np.where(scale == 0, g >= 0, ndtr(g / np.where(scale == 0, 1., scale)))
    delta, s = (tau - mu)[:, None], sd.reshape(len(mu), -1)
    total = np.sqrt(V + s*s)
    theta = np.where(total > 0, cdf(-delta, total), delta < 0)
    z = ndtri(1-alpha)
    feasible = cdf(delta - z*np.sqrt(V), s) @ w
    if z == 0:
        return theta @ w, feasible
    if lognormal is not None:
        loc, spread, offset = lognormal
        v, sign = np.exp(loc), 1. if z > 0 else -1.
        use = ((spread > 0) & ((s == 0) | (abs(z)*spread*np.maximum(v, (delta/z)**2) > .5*s*np.sqrt(v+offset)))).ravel()
        if np.any(use):
            d, su, lo, sp, off = delta[use], s[use], loc[use], spread[use], offset[use]
            mass = cdf(sign*(d - z*np.sqrt(off)), su)
            b = ((d - sign*su*ndtri((mass*ndtr(GH)).clip(1e-300, 1-1e-15)))/z)**2 - off
            term = mass*(b > 0)*cdf(np.log(np.where(b > 0, b, 1.)) - lo, sp)
            feasible[use] = (term if z > 0 else 1. - term) @ GW
    elif ig is not None:
        a, b, offset, scale = ig
        v = scale*b/a
        use = ((scale > 0) & ((s == 0) | (abs(z)*v > 2*s*np.sqrt(a*(v+offset))))).ravel()
        if np.any(use):
            margin = np.maximum(0., (delta[use] + s[use]*GH) if z > 0 else -(delta[use] + s[use]*GH))
            limit = ((margin/z)**2 - offset[use])/scale[use]
            p = gammaincc(a[use], np.divide(b[use], limit, out=np.full_like(limit, np.inf), where=limit > 0))
            feasible[use] = (p if z > 0 else 1. - p) @ GW
    return theta @ w, feasible

def guard(p, n, E, j, alpha, delta=.05):
    w = 6 / (np.pi*j)**2
    b = np.sqrt(np.log(np.pi**2 * n**2 / (3*delta*w))/(2*n))
    return np.where(E/n + b <= alpha, 1., np.where(E/n - b > alpha, 0., p))


class Event:
    """Calibrate exceedances using predictive margins frozen before each block."""
    def __init__(self, prob):
        self.alpha, self.tau = prob.alpha, prob.tau_e
        self.rows, self.y, self.loss, self.mix_loss = [], [], np.zeros(2), 0.
        self.beta, self.cov, self.fitted = np.zeros(1), np.eye(1), 0

    def observe(self, row, forecast, exceed):
        self.rows.append(row.copy())
        self.y.append(exceed)
        likelihood = forecast if exceed else 1 - forecast
        self.mix_loss -= np.log(softmax(-self.loss) @ likelihood)
        self.loss -= np.log(likelihood)

    def unresolved(self, archive, ids):
        status = guard(.5, archive.n[ids], archive.E[ids], ids+1, self.alpha)
        return int(np.count_nonzero(status == .5))

    def predict(self, U, ids, mu, sd, var, archive):
        if self.fitted != len(self.rows):
            h, r = np.array(self.rows).T * (2*np.array(self.y, float)-1)
            def probit(b):
                q = h + r*b[0]
                l = log_ndtr(q)
                mills = np.exp(-.5*q*q - .5*np.log(2*np.pi) - l)
                return (.5*b @ b - l.sum(), b - r @ mills,
                        np.eye(1) + (r*r) @ (mills*(mills+q)))
            self.beta, self.cov = _newton(probit, self.beta)
            self.fitted = len(self.rows)
        p, rows, forecasts = self._scores(U, ids, mu, sd, var)
        if var.clean is not None:
            _, rows, forecasts = self._scores(U, ids, mu, sd, var.shared)
        i = ids[ids >= 0]
        p[ids >= 0] = guard(p[ids >= 0], archive.n[i], archive.E[i], i+1, self.alpha)
        return p.clip(0., 1.), rows, forecasts

    def _scores(self, U, ids, mu, sd, var):
        quad = var.quadrature(U, ids)
        tg, pg = gaussian(self.tau, self.alpha, mu, sd, *quad)
        V, w = quad[:2]
        v = var.predict(U, ids)[:, 2]
        d, b, C = np.sqrt(v+sd**2).clip(1e-6), self.beta[0], self.cov[0, 0]
        h, r = ((mu-self.tau)/d).clip(-6., 6.), np.sqrt(v)/d
        rows = np.column_stack([h, r])
        tt = np.where(v>0, ndtr((h+r*b)/np.sqrt(1+r*r*C)), tg)
        margin = (self.tau-mu)[:, None] - (ndtri(1-self.alpha)+b)*np.sqrt(V)
        scale = np.sqrt(sd[:, None]**2 + V*C)
        pt = np.where(scale>0, ndtr(margin/np.where(scale>0, scale, 1.)), margin>=0) @ w
        p = np.column_stack([pg, pt]) @ softmax(-self.loss)
        # Common positive Bernoulli forecasts for both prequential log scores.
        return p, rows, np.column_stack([tg, tt]).clip(1e-12, 1 - 1e-12)
