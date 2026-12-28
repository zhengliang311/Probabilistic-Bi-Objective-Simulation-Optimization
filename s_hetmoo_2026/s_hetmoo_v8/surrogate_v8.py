"""Fixed-REML conditioning and Gaussian working laws for Stage A0.

Both observation models use the frozen Woodbury fit. The tilted endpoint
changes the posterior location by a normalized likelihood ratio. Its local
Gaussian approximation is specified in CrossingTailModel.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property, lru_cache

import numpy as np
from scipy.integrate import quad
from scipy.linalg import solve_triangular
from scipy.linalg.blas import dger, dsymv, dsyr, dsyrk, dtrmm
from scipy.linalg.lapack import dlauum, dposv, dpotrf, dpotri, dsysv, dtrtri
from scipy.optimize import minimize
from scipy.special import log_ndtr, ndtr, ndtri, owens_t, roots_hermitenorm, roots_legendre

from s_hetmoo_v2 import woodbury_reml as reml
from s_hetmoo_v2.tail_process import fit_sectp_tail_model, recondition_sectp_tail_model


def _variance_covariance(P, lam, n, H, kappa):
    """Consume P, pushing the two diagonal noise factors onto the thin design."""
    scaled = lam[:, None] * H
    np.square(P, out=P)
    info = scaled.T @ P @ scaled + H.T @ ((n - 1.)[:, None] * H)
    prior = np.diag([.001] + [.08] * (H.shape[1] - 1))
    return kappa * np.linalg.inv(.5 * info + prior)


class CachedWoodburyGP(reml.WoodburyREMLModel):
    """A single fixed-hyperparameter model, reconditioned in place.

    A fresh wrapper is created at each full REML fit. The Cholesky and its
    inverse are updated together so prefix screening needs no dense solve.
    """

    def __init__(self, model: reml.WoodburyREMLModel, legacy_train_shortcut: bool = False,
                 *, need_var_cov: bool = True):
        self.legacy_train_shortcut = legacy_train_shortcut
        self.need_var_cov = need_var_cov
        self.fallback_count = 0
        self.fallback_reason = None
        self._load(model)

    def _load(self, model):
        super().__init__(**vars(model))
        self.L_inv = model.L_inv.copy()
        self.K_train = _matern52_and_derivs(
            self.Z_train, self.log_sf2, self.log_slin2, self.log_phi, self.z_center
        )[0]
        C = self.K_train.copy()
        C[np.diag_indices_from(C)] += self._nugget()
        self.L = reml._cholesky_safe(C)
        self.W = self.L_inv.T @ self.L_inv
        self._fixed = self._parameters()
        self._cache_features()

    def _parameters(self):
        return (self.basis_type, self.log_sf2, self.log_slin2, self.y_shift, self.y_scale,
                self.jitter, tuple(self.log_phi), tuple(self.z_center), tuple(self.psi_mean),
                tuple(self.psi_std), tuple(self.sel_var_cols), tuple(self.beta_eta), self.eta_bounds)

    @property
    def a(self):
        return self.C_inv_1

    @property
    def D(self):
        return self.denom_1

    def _nugget(self):
        return np.exp(self.eta_std_train) / self.n_arr + self.jitter

    @property
    def legacy_mean_gap(self):
        return float(self.y_scale * self.jitter * np.max(np.abs(self.Py)))

    def _cache_features(self):
        self.L_inv_T = np.ascontiguousarray(self.L_inv.T)
        self._scale = np.sqrt(np.exp(self.log_phi))
        self._zw = self.Z_train * self._scale
        self._sq = np.sum(self._zw**2, axis=1)
        self._zc = self.Z_train - self.z_center

    def linear_terms(self, Z):
        """Common to all three responses in the selected training basis."""
        zc = Z - self.z_center
        linear = zc @ self._zc.T
        linear /= self.dim
        return linear, np.sum(zc * zc, axis=1) / self.dim

    def _kernel(self, Z, K_lin=None, zc_sq=None):
        if K_lin is None:
            K_lin, zc_sq = self.linear_terms(Z)
        zw = Z * self._scale
        sq = np.sum(zw**2, axis=1)
        sf, sl = np.exp(self.log_sf2), np.exp(self.log_slin2)
        # Keep the Matérn temporaries small even for 1,600 x 800 queries.
        out = np.empty((len(Z), len(self._sq)))
        size = 64 * max(1, 512 // len(self._sq))
        t = np.empty_like(out[:size])
        tmp = np.empty_like(t)
        for start in range(0, len(Z), size):
            rows = slice(start, start + size)
            k = out[rows]
            t, tmp = t[:len(k)], tmp[:len(k)]
            np.matmul(zw[rows], self._zw.T, out=k)
            k *= -2.
            np.add(sq[rows, None], self._sq, out=tmp)
            k += tmp
            np.maximum(k, 0., out=k)
            np.sqrt(k, out=t)
            t *= -reml.SQRT5
            k *= reml.FIVE_THIRDS
            np.subtract(1., t, out=tmp)
            k += tmp
            k *= np.exp(t, out=t)
            k *= sf
            np.multiply(K_lin[rows], sl, out=tmp)
            k += tmp
        return out, sf + sl * zc_sq

    def _features(self, Z):
        if not len(self.sel_var_cols):
            return np.ones((len(Z), 1))
        return np.column_stack((np.ones(len(Z)), self._standardize_psi(Z)[:, self.sel_var_cols]))

    def log_var_z(self, Z, *, variance=True):
        H = self._features(Z)
        eta = np.clip(H @ self.beta_eta, *self.eta_bounds) + 2.*np.log(self.y_scale)
        if not variance:
            return eta
        vh = np.maximum(np.sum((H @ self.cov_beta_eta)*H, axis=1), 1.e-8)
        return eta, vh

    def train_posteriors_and_lodo(self):
        if self.legacy_train_shortcut:
            return super().train_posteriors_and_lodo()
        d = self._nugget()
        m = self.ybar_std - d * self.Py
        v = np.maximum(d * (1. - d * self.P_diag), 1.e-10)
        return (self.y_shift + self.y_scale * m, self.y_scale**2 * v,
                self.y_scale**2 * np.exp(self.eta_std_train))

    def predict_mean(self, u):
        return self.predict_mean_and_var_bound(u, len(self.n_arr))

    def predict_mean_and_var_bound(self, u, prefix_r=64):
        """Exact mean and a monotone upper bound on latent variance in raw units."""
        Z = np.atleast_2d(reml.transform_basis(u, self.basis_type))
        return self.predict_z(Z, prefix_r)

    def predict_z(self, Z, prefix_r=None, cache=None, *, linear=()):
        k, kxx = self._kernel(Z, *linear)
        m = k.shape[1]
        r = m if prefix_r is None else min(max(int(prefix_r), 0), m)
        if r >= 64 and len(k) >= 32:
            proj = dtrmm(1., self.L_inv_T[:r, :r].T, k[:, :r].T, lower=1).T
        else:
            proj = k[:, :r] @ self.L_inv_T[:r, :r]
        mu = self.beta0 + k @ self.Py
        v = kxx - np.einsum('ij,ij->i', proj, proj) + (1. - k @ self.a)**2 / self.D
        if cache is not None:
            cache.append((k, r, v))
        return self.y_shift + self.y_scale * mu, self.y_scale**2 * np.maximum(v, 1.e-10)

    def finish_variance(self, cached, rows):
        """Subtract the missing squared norm, reusing all prefix products."""
        k, r, v = cached
        v = v[rows]
        if r < k.shape[1]:
            if k.shape[1] >= 3*r and len(rows) >= 16:
                # Multiply by the triangular inverse in place on the gathered
                # rows. Only the suffix contributes to the remaining norm.
                rest = dtrmm(1., self.L_inv_T.T, k[rows].T, lower=1, overwrite_b=1).T[:, r:]
            else:
                rest = k[rows] @ self.L_inv_T[:, r:]
            v -= np.einsum('ij,ij->i', rest, rest)
        return self.y_scale**2 * np.maximum(v, 1.e-10)

    def posterior_cov(self, u):
        """Training-by-query covariance under universal kriging, in raw units."""
        k = self._kernel(np.atleast_2d(reml.transform_basis(u, self.basis_type)))[0]
        return self.y_scale**2 * self._nugget()[:, None] * (
            self.W @ k.T + np.outer(self.a, (1. - k @ self.a) / self.D))

    def _repeat(self, i, delta):
        w = self.W[:, i]
        den = 1. + delta * w[i]
        if not den > 1.e-10:
            raise np.linalg.LinAlgError("unstable diagonal edit")
        # Both triangles are subsequently read. GER on the Fortran view
        # updates them in place without a dense outer product or a mirror.
        w = w.copy()
        dger(-delta / den, w, w, a=self.W.T, overwrite_a=1)
        # C' = L (I + delta u u^T) L^T. Both the inner Cholesky B and
        # its inverse are semiseparable. Apply L B and B^-1 L^-1 via
        # suffix and prefix sums on the affected triangular blocks.
        u = self.L_inv[i:, i].copy()
        d = 1. + delta * np.cumsum(u * u)
        if not d[-1] > 1.e-10:
            raise np.linalg.LinAlgError("unstable Cholesky downdate")
        d0 = np.r_[1., d[:-1]]
        coeff = (delta * u) / np.sqrt(d * d0)
        L = self.L[i:, i:]
        Li = self.L_inv[i:, :]
        suffix = np.cumsum((L * u)[:, ::-1], axis=1)[:, ::-1]
        prefix = np.cumsum(u[:, None] * Li, axis=0)
        L *= np.sqrt(d / d0)
        L[:, :-1] += suffix[:, 1:] * coeff[:-1]
        Li *= np.sqrt(d0 / d)[:, None]
        Li[1:] -= coeff[1:, None] * prefix[:-1]

    def _append(self, z, nugget):
        k, var = self._kernel(z[None, :])
        k, var = k[0], var[0]
        # Factor the projection instead of applying the dense precision
        # directly. Near noiseless sites the latter loses digits in the
        # Schur complement and triggers avoidable full reconditioning.
        v = self.L_inv @ k
        a = self.L_inv_T @ v
        s = var + nugget - v @ v
        if not s > 1.e-10 * (var + nugget):
            raise np.linalg.LinAlgError("unstable Schur complement")
        root = np.sqrt(s)
        m = len(a)

        def enlarge(A):
            result = np.empty((m+1, m+1))
            result[:m, :m] = A
            result[:, m] = result[m, :] = 0.
            return result

        self.L, self.L_inv, self.K_train, self.W = map(
            enlarge, (self.L, self.L_inv, self.K_train, self.W))
        self.L[-1, :-1], self.L[-1, -1] = v, root
        self.L_inv[-1, :-1], self.L_inv[-1, -1] = -a / root, 1. / root
        self.K_train[-1, :-1] = self.K_train[:-1, -1] = k
        self.K_train[-1, -1] = var
        padded = np.append(a, 0.)
        dger(1. / s, padded, padded, a=self.W.T, overwrite_a=1)
        self.W[-1, :-1] = self.W[:-1, -1] = -a / s
        self.W[-1, -1] = 1. / s

    def recondition(self, u_train, n_arr, ybar, sse):
        """Update one paid edit, or rebuild at changed parameters / unsafe residuals."""
        n = np.asarray(n_arr, dtype=float)
        Z = reml.transform_basis(u_train, self.basis_type)
        H = self._features(Z)
        eta = np.clip(H @ self.beta_eta, *self.eta_bounds)
        m = len(self.n_arr)
        changes = np.flatnonzero(n[:m] != self.n_arr) if len(n) >= m else []
        try:
            if (self._parameters() != self._fixed or not np.array_equal(Z[:m], self.Z_train)
                    or np.max(np.abs(eta[:m] - self.eta_std_train)) > 1.e-13):
                raise np.linalg.LinAlgError("changed conditioning basis")
            if len(n) == m and len(changes) == 1:
                i = changes[0]
                self._repeat(i, np.exp(eta[i]) * (1. / n[i] - 1. / self.n_arr[i]))
            elif len(n) == m + 1 and len(changes) == 0:
                i = m
                self._append(Z[i], np.exp(eta[i]) / n[i] + self.jitter)
            else:
                raise np.linalg.LinAlgError("multiple edits")
            self.Z_train, self.eta_std_train, self.n_arr = Z, eta, n.copy()
            self.ybar_std = (ybar - self.y_shift) / self.y_scale
            self.sse_std = sse / self.y_scale**2
            self._refresh_gls(H, i)
            self._cache_features()
        except np.linalg.LinAlgError as exc:
            self.fallback_count += 1
            self.fallback_reason = str(exc)
            self._load(reml.recondition_woodbury_reml_model(self, u_train, n, ybar, sse))
        return self

    def _refresh_gls(self, H, i):
        if self.need_var_cov:
            self.C_inv_1 = self.W.sum(axis=1)
        else:
            rhs = np.column_stack((np.ones(len(self.W)), self.ybar_std))
            self.C_inv_1, Wy = (self.W @ rhs).T
        self.denom_1 = self.a.sum()
        if not self.D > 0.:
            raise np.linalg.LinAlgError("nonpositive kriging precision")
        self.beta0 = float(self.a @ self.ybar_std / self.D)
        if self.need_var_cov:
            P = np.outer(self.a, self.a)
            P /= self.D
            np.subtract(self.W, P, out=P)
            self.P_diag = np.maximum(np.diag(P), 1.e-12)
            self.Py = P @ self.ybar_std
        else:
            # The two objective models need only diag(P), Py and the noise mean.
            self.P_diag = np.maximum(self.W.diagonal() - self.a * self.a / self.D, 1.e-12)
            self.Py = Wy - self.a * self.beta0
            self.cov_beta_eta = None
        d = self._nugget()
        w = self.W[:, i]
        check, resid = (self.K_train @ np.column_stack((w, self.Py))).T
        check += d * w
        check[i] -= 1.
        resid += d * self.Py + self.beta0 - self.ybar_std
        tri = self.L @ self.L_inv[:, i]
        tri[i] -= 1.
        if not np.max(np.abs((check, resid, tri))) < 1.e-8:
            raise np.linalg.LinAlgError("inverse or GLS residual")
        if self.need_var_cov:
            lam = np.exp(self.eta_std_train) / self.n_arr
            self.cov_beta_eta = _variance_covariance(P, lam, self.n_arr, H, self.c_kappa)
        pe = np.sum((self.n_arr - 1.) * self.eta_std_train
                    + self.sse_std * np.exp(-self.eta_std_train))
        self.ell_reml = -.5 * (pe + 2. * np.log(np.diag(self.L)).sum()
                              + np.log(self.D) + self.ybar_std @ self.Py)


_LOG2PI = np.log(2. * np.pi)


@lru_cache(None)
def _normal_nodes(order):
    x, w = roots_hermitenorm(order)
    return x, w / w.sum()


def _average(a, w):
    # Keep the reduction order independent of the number of survivors.
    # BLAS can change its summation tree for singleton or short batches.
    return np.einsum("...j,j->...", a, w)


def crossing_log_ratio(z, b, kappa, za, n, E):
    """Side-probability correction to the Gaussian density, including both sides."""
    g = za + np.exp(.5 * kappa) * (z - za + b)
    return E * (log_ndtr(g) - log_ndtr(z)) + (n - E) * (log_ndtr(-g) - log_ndtr(-z))


def site_log_likelihood(mu, h, b, kappa, tau_e, za, n, E, ybar, sse):
    """Complete normalized batch log density from the four site summaries."""
    base = -.5 * (n * (_LOG2PI + h) + (sse + n * (ybar - mu)**2) * np.exp(-h))
    z = (mu - tau_e) * np.exp(-.5 * h)
    return base + crossing_log_ratio(z, b, kappa, za, n, E)


def _normal_leq(gap, var):
    sd = np.sqrt(np.maximum(var, 0.))
    return np.where(sd > 0., ndtr(gap / np.where(sd > 0., sd, 1.)), gap >= 0.)


def _inverse_sd(h, vh, degree):
    return np.exp(-.5 * (h[:, None] + np.sqrt(vh)[:, None] * _normal_nodes(degree)[0]))


@lru_cache(None)
def _admission_orders(order):
    return tuple(order * 2**j for j in range(5 if order == 16 else 4))


def crossing_admission(mu, h, v_mu, v_h, b, v_b, cov_mu_b, tau_e, za, order=48, *,
                       shared_u=None):
    """Integrate out location and b conditionally, then log variance in 1D.

    The working fit makes h independent of (mu,b). Its conditional covariance
    may be singular. Refine poorly resolved transitions by adaptive quadrature.
    """
    inputs = np.broadcast_arrays(mu, h, v_mu, v_h, b, v_b, cov_mu_b)
    m, h0, vm, vh, offset, vb, cross = (a.reshape(-1, 1) for a in inputs)
    independent = np.isscalar(cov_mu_b) and cov_mu_b == 0.
    location_only = independent and np.isscalar(v_b) and v_b == 0. and np.all(vm > 0.)
    dm, db = m - tau_e, za - offset
    if location_only:
        sd = np.sqrt(vm)

    def rule(degree, ix=slice(None)):
        x, w = _normal_nodes(degree)
        u = (shared_u[degree] if shared_u is not None and degree in shared_u else
             np.exp(-.5 * (h0[ix] + np.sqrt(vh[ix]) * x)))
        if location_only:
            z = (db[ix] / u - dm[ix]) / sd[ix]
        else:
            gap = db[ix] - u * dm[ix]
            var = u*u*vm[ix] + vb[ix]
            if not independent:
                var += 2*u*cross[ix]
            if not np.all(var > 0.):
                return _average(_normal_leq(gap, var), w)
            z = gap / np.sqrt(var)
        return _average(ndtr(z, out=z), w)
    pi = rule(order)
    # A deterministic conditional margin is an indicator in h. Two even
    # Hermite rules can agree spuriously when its step lies between nodes.
    atom = ((vm == 0.) & (vb == 0.) & (vh > 0.)).ravel()
    if np.any(atom):
        z, t = m[atom, 0] - tau_e, za - offset[atom, 0]
        same = z * t > 0.
        exact = ((z <= 0.) & (t >= 0.)).astype(float)
        threshold = -2. * np.log(t[same] / z[same])
        exact[same] = ndtr(np.sign(z[same]) * (h0[atom, 0][same] - threshold)
                           / np.sqrt(vh[atom, 0][same]))
        pi[atom] = exact
    # Near an atom even two rules can both see a perfect step. At its
    # zero, conditional SD divided by the margin derivative gives the
    # transition width in standard-normal units. Resolve narrow steps
    # directly, including both sides of the smoothing region in quad.
    prod = dm * db
    scaled = vm * db**2 + vb * dm**2
    if not independent:
        scaled += 2 * cross * prod
    narrow = ((prod > 0.) & (scaled < (.0625 * prod)**2 * vh)).ravel() & ~atom
    if np.any(narrow):
        # A step beyond the integration interval cannot split the rule.
        # Keep ordinary refinement there instead of forcing costly quad.
        center = -2.*np.log(db[narrow, 0]/dm[narrow, 0]) - h0[narrow, 0]
        narrow[narrow] = np.abs(center) <= 10.*np.sqrt(vh[narrow, 0])
    difficult = np.flatnonzero(~(atom | narrow) & (np.abs(pi - rule(order // 2)) > 1.e-10))
    for degree in _admission_orders(order)[1:]:
        if not len(difficult):
            break
        refined = rule(degree, difficult)
        residual = np.abs(refined - pi[difficult])
        pi[difficult] = refined
        difficult = difficult[residual > 1.e-10]
    if np.any(narrow):
        difficult = np.r_[difficult, np.flatnonzero(narrow)]
    for i in difficult:
        mi, hi, vi, wh, bi, wi, ci = (a.flat[i] for a in inputs)
        def density(t):
            u = np.exp(-.5 * (hi + np.sqrt(wh) * t))
            gap, var = za - bi - u * (mi - tau_e), u*u*vi + 2*u*ci + wi
            value = ndtr(gap / np.sqrt(var)) if var > 0. else float(gap >= 0.)
            return value * np.exp(-.5 * (t*t + _LOG2PI))
        knots = [0.]
        if wh > 0. and (za - bi) * (mi - tau_e) > 0.:
            root = (-2. * np.log((za - bi) / (mi - tau_e)) - hi) / np.sqrt(wh)
            if -10. < root < 10.:
                knots.append(root)
                if narrow[i]:
                    width = 2.*np.sqrt(max(0., scaled[i, 0])/wh) / prod[i, 0]
                    knots.extend([root-10.*width, root+10.*width])
        pi[i] = quad(density, -10., 10., points=knots, epsabs=2.e-12, epsrel=2.e-12)[0]
    return np.clip(pi.reshape(inputs[0].shape), 0., 1.)


@lru_cache(None)
def _admission_bins(order):
    """Positive bin masses for the normal law and each possible final rule."""
    x = np.array([-8., -4., -2., -1., 0., 1., 2., 4., 8.])
    masses = [np.diff(np.r_[0., ndtr(x), 1.])]
    for degree in _admission_orders(order):
        nodes, w = _normal_nodes(degree)
        masses.append(np.bincount(np.searchsorted(x, nodes), weights=w, minlength=len(x)+1))
    return x, np.array(masses).T


def _prefix_crossing(mu, vm, u, masses, b, vb, tau_e, za):
    """An upper bound independent of the adaptive quadrature stopping degree.

    Write A=b-za, D=mu-tau_e. For A,D >= 0 an increase in vm raises
    Phi(-(A+D*u)/sqrt(vb+vm*u²)). The derivative of the positive ratio
    has sign D*vb-A*vm*u, hence its minimum on each u bin is at an end.
    Bound each bin before summing with any of the possible positive rules,
    including the continuous normal law. On either unbounded outer bin a
    nonpositive argument gives 1/2. A deterministic equality can attain 1.
    """
    result = np.ones(len(mu))
    if b < za:
        return result
    use = np.flatnonzero(mu > tau_e if b == za else mu >= tau_e)
    if not len(use):
        return result
    z = u[use]
    gap = za - b - z * (mu[use, None] - tau_e)
    var = z*z * vm[use, None] + vb
    values = ndtr(gap / np.sqrt(var)) if np.all(var > 0.) else _normal_leq(gap, var)
    upper = np.full((len(use), len(masses)), .5)
    np.maximum(values[:, :-1], values[:, 1:], out=upper[:, 1:-1])
    result[use] = np.max(upper @ masses, axis=1)
    return result


def _probit_nodes(m, v):
    a = m / np.sqrt(1. + v)
    return a, v, ndtr(-np.abs(a))


_VAR_X, _VAR_W = roots_legendre(20)
_VAR_X = (_VAR_X + 1.) / 2.
_VAR_W /= 2.*np.pi


def _exact_variance(a, v, s):
    """Reflect Z about zero when a>0, so s is always the smaller mean."""
    d2 = 1. + 2.*v
    d = np.sqrt(d2)
    # For small innovations even s-2T-s² can lose all digits. Evaluate
    # 2[T(a,1)-T(a,1/d)] as a single positive integral when the limits
    # nearly coincide or the integral starts beyond 3.5 Gaussian SDs.
    active = (v > 0.) & (s > 0.)
    small = ((a*a > 3.5**2*d2) | (v < 1.e-3)) & active
    delta = owens_t(a, 1./d, where=active & ~small, out=np.zeros_like(s))
    var = s*(1.-s) - 2.*delta
    if np.any(small):
        x, u, z = (arr[small] for arr in np.broadcast_arrays(a, v, d))
        left = 1./z
        width = 2.*u / (z*(1.+z))
        # Stop after an exponent drop of 48 in the decreasing integrand.
        radius2 = 96. / np.maximum(x*x, 1.)
        width = np.minimum(width, radius2 / (np.sqrt(radius2 + left*left) + left))
        t = left[:, None] + width[:, None]*_VAR_X
        scale = 1. + t*t
        var = np.asarray(var)
        var[small] = width * _average(np.exp(-.5*(x*x)[:, None]*scale)/scale, _VAR_W)
    # At tiny v the exact variance and its Poincare bound can differ by
    # less than an ulp of s. Enforce both analytic bounds after rounding.
    return np.clip(var, 0., _upper_variance(a, v, s))


def _upper_variance(a, v, s):
    d = 1. + 2.*v
    var = v * np.exp(-a*a * ((1.+v)/d)) / (2.*np.pi*np.sqrt(d))
    return np.minimum(s*(1.-s), var)


def _exact_second(a, v, first):
    s = ndtr(-np.abs(a))
    return np.minimum(first, first*first + _exact_variance(a, v, s))


def _upper_second(a, v, first):
    s = ndtr(-np.abs(a))
    return np.minimum(first, first*first + _upper_variance(a, v, s))


def probit_moments(m, v):
    """E[Phi(Z)] and E[Phi(Z)^2] given Z ~ N(m,v)."""
    a = np.asarray(m) / np.sqrt(1. + v)
    q = ndtr(a)
    return q, _exact_second(a, np.asarray(v), q)


def probit_poincare(m, v):
    """Exact first moment and Gaussian Poincare upper bound on the second."""
    a = np.asarray(m) / np.sqrt(1. + v)
    q = ndtr(a)
    return q, _upper_second(a, v, q)


def _node_rows(nodes, rows):
    return nodes if rows is None else tuple(a[rows] for a in nodes)


@dataclass
class TailPrediction:
    pi: np.ndarray
    qbar: np.ndarray
    var_q: np.ndarray | None
    experts: np.ndarray
    m_zeta: np.ndarray
    sbar: np.ndarray
    fields: tuple = ()
    nodes: tuple = ()

    def rho(self, b):
        if self.var_q is None:
            raise ValueError("request second moments before computing rho")
        denom = self.sbar * (1. - self.sbar)
        lam = np.divide(self.var_q, denom, where=denom > 0., out=np.zeros_like(denom))
        return np.sqrt(b * lam / (1. + (b - 1.) * lam))


class SECTPTailAdapter:
    """Parent BMA probit with the same moment functional as the crossing model."""
    def __init__(self, tau_e, alpha=.05):
        self.tau_e, self.alpha, self.za = tau_e, alpha, ndtri(alpha)
        self.model = None
        self.weights = np.array([1., 0.])
        self.losses = np.zeros(3)

    def fit(self, gp, raw_y3_lists, refit=True, refit_tail=True):
        self.gp = gp
        if refit or self.model is None:
            self.model = fit_sectp_tail_model(gp, raw_y3_lists, self.tau_e, alpha=self.alpha)
        elif refit_tail and len(raw_y3_lists) >= 15:
            self.model = recondition_sectp_tail_model(
                self.model, gp, raw_y3_lists, self.tau_e, alpha=self.alpha)
        return self

    def _components(self, U, Z, is_train, prefix_r=None, cache=None, linear=()):
        h, vh = self.gp.log_var_z(Z)
        if is_train:
            mu, vm, noise = self.gp.train_posteriors_and_lodo()
        else:
            mu, vm = self.gp.predict_z(Z, prefix_r, cache, linear=linear)
            noise = np.exp(h)
        noise = np.maximum(noise, 1.e-10)
        z = (mu - self.tau_e) / np.sqrt(noise)
        if is_train and len(self.model.Z_train) == len(z):
            delta, vd = self.model.train_predict()
        else:
            delta, vd = self.model.predict(U, z_base=z)
        return z + delta, vm, noise, .25*z*z*vh, vd

    def _admission(self, m, v):
        return ndtr(np.clip((self.za - m) / np.sqrt(v), -10., 10.))

    def admission_bound(self, fields):
        m, v = fields
        return np.where(m >= self.za, self._admission(m, v), 1.)

    def prefix_admission(self, U, Z, prefix_r=64, *, linear=()):
        cache = []
        m, vm, noise, vh, vd = self._components(U, Z, False, prefix_r, cache, linear)
        fields = m, np.maximum(vm/noise + vh + vd, 1.e-10)
        return self.admission_bound(fields), (cache[0], m, noise, vh, vd)

    def finish_admission(self, cache, rows):
        gp_cache, m, noise, vh, vd = cache
        vm = self.gp.finish_variance(gp_cache, rows)
        fields = m[rows], np.maximum(vm/noise[rows] + vh[rows] + vd[rows], 1.e-10)
        return self._admission(*fields), fields

    def predict(self, U, is_train=False, second=True, *, Z=None, linear=()):
        if Z is None:
            Z = np.atleast_2d(reml.transform_basis(U, self.gp.basis_type))
        m, vm, noise, vh, vd = self._components(U, Z, is_train, linear=linear)
        fields = m, np.maximum(vm/noise + vh + vd, 1.e-10)
        return self.from_fields(self._admission(*fields), fields, second)

    def poincare_bounds(self, pi, fields, active_only=True, *, cache=None):
        nodes = cache or _probit_nodes(*fields)
        return self._prediction(pi, fields, nodes, _upper_variance)

    def from_fields(self, pi, fields, second=True, *, active_only=False, cache=None, rows=None):
        nodes = _node_rows(cache, rows) if cache else _probit_nodes(*fields)
        return self._prediction(pi, fields, nodes, _exact_variance if second else None)

    @staticmethod
    def _prediction(pi, fields, nodes, within):
        a, _, s = nodes
        q = np.where(a > 0., 1.-s, s)
        variance = within(*nodes) if within else None
        forecast = np.clip(q, np.finfo(float).tiny, np.nextafter(1., 0.))
        return TailPrediction(pi, q, variance, np.column_stack((forecast, forecast)), fields[0], s, fields,
                              () if within is _exact_variance else nodes)

    def observe(self, experts, event):
        """The single SECTP law has no aggregation weights to update."""


def _ratio_gradient(z, g, n, E):
    """Partial derivatives in the two probits, before applying the chain rule."""
    def score(x):
        log_pdf = -.5 * (x*x + _LOG2PI)
        return E * np.exp(log_pdf - log_ndtr(x)) - (n - E) * np.exp(log_pdf - log_ndtr(-x))
    return -score(z), score(g)


def _tilt_step(R, W, B, D, r, common_grad):
    """Solve the exact Newton system, returning None for nonpositive curvature.

    The blocks are R(I+WR), RB and D. Write diag(W)=GJG, J=diag(+/-1).
    Woodbury gives (I+WR)^-1 = I-G(J+GRG)^-1 GR without inverting R.
    By Schur inertia the site Hessian is positive iff J+GRG has the inertia
    of J. Each paired Bunch-Kaufman pivot contributes one negative eigenvalue.
    """
    m = len(W)
    G = np.sqrt(np.abs(W))
    M = G[:, None] * R
    M *= G
    M.flat[::m+1] += np.where(W < 0., -1., 1.)
    rhs = np.column_stack((r, B))
    proj = R @ rhs
    ld, piv, solved, info = dsysv(M.T, (proj.T * G).T, lwork=m*64,
                                  overwrite_a=True, overwrite_b=True)
    neg = np.count_nonzero((piv > 0) & (ld.diagonal() < 0.)) + np.count_nonzero(piv < 0)//2
    if info or neg != np.count_nonzero(W < 0.):
        return None
    rhs -= G[:, None] * solved
    correction = proj[:, 1:].T @ rhs
    _, common, info = dposv(D - correction[:, 1:], common_grad - correction[:, 0])
    if info:
        return None
    return np.concatenate((rhs[:, 0] - rhs[:, 1:] @ common, common))


def _tilt_newton(R, z0, n, E, za, x0):
    """Damped Newton in the original site and (b, kappa) coordinates."""
    pa, pk = 1. / .75**2, 1. / .60**2
    F = n - E

    def probit(t):
        pos, neg = log_ndtr(t), log_ndtr(-t)
        log_pdf = -.5 * (t*t + _LOG2PI)
        u, v = np.exp(log_pdf - pos), np.exp(log_pdf - neg)
        # Log likelihood, score, and negative second derivative.
        return E @ pos + F @ neg, E*u - F*v, E*u*(t+u) + F*v*(v-t)

    def evaluate(x):
        w, b, k = x[:-2], x[-2], x[-1]
        shift = R @ w
        z, s = z0 + shift, np.exp(.5 * k)
        t = s * (z - za + b)
        pz, hz, az = probit(z)
        pg, hg, ag = probit(za + t)
        cost = .5 * (w @ shift + pa*(s*b)**2 + pk*k*k - k) + (pz - pg)
        r = w + hz - s*hg
        grad = np.empty_like(x)
        grad[:-2] = R @ r
        grad[-2] = pa*s*s*b - s*hg.sum()
        grad[-1] = .5 * (pa*(s*b)**2 - 1. - hg @ t) + pk*k
        W = s*s*ag - az
        h = t*ag - hg
        B = np.column_stack((s*s*ag, .5*s*h))
        cross = pa*s*s*b + .5*s*h.sum()
        D = np.array([[s*s*(pa + ag.sum()), cross],
                      [cross, pk + .5*pa*(s*b)**2 + .25*t @ h]])
        return cost, grad, (W, B, D, r, grad[-2:])

    x = x0
    cost, grad, blocks = evaluate(x)
    it = 0
    while True:
        residual = np.max(np.abs(grad))
        if residual < 1.e-9:
            return x, cost, grad, it, None
        step = _tilt_step(R, *blocks)
        if step is None:
            return x, cost, grad, it, "indefinite Newton curvature"
        slope = grad @ step
        if not slope > 0.:
            return x, cost, grad, it, "non-descent Newton direction"
        rate = 1.
        while rate > 1.e-10:
            # A nearly singular Newton system can propose a huge tilt
            # before damping. An unrepresentable trial cannot establish
            # descent. Backtrack on the same ray without clipping kappa.
            try:
                with np.errstate(over="raise", invalid="raise"):
                    trial = x - rate * step
                    value, gradient, terms = evaluate(trial)
            except FloatingPointError:
                rate *= .5
                continue
            # The decrease can be smaller than roundoff in the two probit sums.
            target = cost - 1.e-4*rate*slope
            if ((value < cost and value <= target) or
                    (value <= target + 16*np.finfo(float).eps*(len(n)+abs(cost))
                     and np.max(np.abs(gradient)) < residual)):
                x, cost, grad, blocks = trial, value, gradient, terms
                it += 1
                break
            rate *= .5
        else:
            return x, cost, grad, it, "non-descent Newton step"


@lru_cache(None)
def _moment_weights(order):
    _, w = _normal_nodes(order)
    return w, np.outer(w, w).ravel()


class CrossingTailModel:
    """Gaussian (G) and normalized tilted (T) endpoints with predictable mixing.

    Conditional on the fitted REML scale field, let R be the posterior
    covariance of the training locations in noise-SD units. Parameterize
    their shift as R w. Its quadratic cost is w' R w / 2. Only log R_site
    is added to this *posterior* objective. The G and T fitted locations
    therefore differ even when their GP kernel and Fisher scale law agree.

    The approximation keeps the G location covariance and REML log-variance
    covariance for T. A joint b,kappa Gaussian uses the Fisher metric at
    the fitted mode. These three blocks are independent. Within the tilt
    block we condition b on kappa for each exceedance-probability integral.
    Priors on (a,kappa) have SDs (.75,.60) as in the preceding crossing fit.
    """

    def __init__(self, tau_e, alpha=.05, moment_order=10):
        self.tau_e, self.alpha, self.za = tau_e, alpha, ndtri(alpha)
        self.weights = np.full(2, .5)
        self.losses = np.zeros(3)
        self.moment_order = moment_order
        self.b = self.kappa = 0.
        self._w = np.empty(0)

    def observe(self, experts, event):
        """Score one previously forecast bit, normalize once, then permit refitting."""
        p = np.asarray(experts, dtype=float)
        if not event:
            p = 1. - p
        with np.errstate(divide="ignore"):
            log_p = np.log(p)
        if not np.any(p > 0.):
            raise ValueError("both endpoints assign zero probability to the observed bit")
        log_w = -self.losses[:2]
        log_w -= np.logaddexp(*log_w)
        log_w += log_p
        log_mix = np.logaddexp(*log_w)
        self.losses[:2] -= log_p
        self.losses[2] -= log_mix
        self.weights = np.exp(log_w - log_mix)

    def batch_log_likelihood(self, mu, b, kappa):
        """Complete raw-observation log likelihood at fixed log variances."""
        gp = self.gp
        ybar = gp.y_shift + gp.y_scale * gp.ybar_std
        return site_log_likelihood(mu, self._h, b, kappa, self.tau_e, self.za, gp.n_arr,
                                   self._events, ybar, gp.y_scale**2 * gp.sse_std).sum()

    def fit(self, gp, raw_y3_lists, refit=True, refit_tail=True):
        """Re-optimize the T location correction on every paid archive edit."""
        self.gp = gp
        self._events = np.fromiter((sum(1 for value in obs if value > self.tau_e)
                                    for obs in raw_y3_lists), int, count=len(raw_y3_lists))
        self._h = gp.eta_std_train + 2. * np.log(gp.y_scale)
        sd = np.exp(.5 * self._h)
        mu = gp.train_posteriors_and_lodo()[0]
        z0, n, E = (mu - self.tau_e) / sd, gp.n_arr, self._events
        d = gp._nugget()
        P = np.outer(gp.a, gp.a)
        P /= gp.D
        np.subtract(gp.W, P, out=P)
        scale = gp.y_scale / sd
        s_vec = d * scale
        R = (-s_vec)[:, None] * P
        R *= s_vec
        R.flat[::len(n)+1] += d * scale**2
        pa, pk = 1. / .75**2, 1. / .60**2
        x0 = np.zeros(len(n) + 2)
        size = min(len(self._w), len(n))
        x0[:size] = self._w[:size]
        x0[-2:] = self.b, self.kappa
        x, cost, gradient, nit, failure = _tilt_newton(R, z0, n, E, self.za, x0)
        self.fit_success = self.first_fit_success = failure is None
        self.fit_message = self.first_fit_message = failure or "Newton converged"
        self.fit_iterations = self.first_fit_iterations = nit
        if failure:
            # Retry from the same iterate in white coordinates u=L.T @ w.
            # Then Rw=Lu and w.T Rw=u.T u, so the objective is unchanged.
            L = np.linalg.cholesky(.5 * (R + R.T))
            norm = np.sqrt(len(n))

            def objective(white):
                u = white[:-2]
                b, k = white[-2:] / norm
                s = np.exp(.5 * k)
                z = z0 + L @ u
                g = self.za + s * (z - self.za + b)
                dz, dg = _ratio_gradient(z, g, n, E)
                value = .5 * (u @ u + pa*(s*b)**2 + pk*k*k - k)
                value -= crossing_log_ratio(z, b, k, self.za, n, E).sum()
                grad = np.empty_like(white)
                grad[:-2] = u - L.T @ (dz + s*dg)
                grad[-2] = pa*s*s*b - s*dg.sum()
                grad[-1] = .5 * (pa*(s*b)**2 - 1. - dg @ (g - self.za)) + pk*k
                grad[-2:] /= norm
                return value, grad

            start = np.concatenate((L.T @ x[:-2], x[-2:] * norm))
            retry = minimize(objective, start, jac=True, method="L-BFGS-B",
                             options={"maxiter": 200, "ftol": 1.e-13, "gtol": 1.e-10})
            self.fit_iterations += int(retry.nit)
            self.fit_message = str(retry.message)
            if retry.fun <= cost:
                candidate = np.concatenate((solve_triangular(L.T, retry.x[:-2]),
                                            retry.x[-2:] / norm))
                x, cost, gradient, nit, failure = _tilt_newton(R, z0, n, E, self.za, candidate)
                self.fit_iterations += nit
                self.fit_success = failure is None
                self.fit_message = failure or "Whitened L-BFGS-B and Newton converged"
        self.fit_cost = float(cost)
        self.fit_gradient = float(np.max(np.abs(gradient)))
        self._w, self.b, self.kappa = x[:-2], x[-2], x[-1]
        s = np.exp(.5 * self.kappa)
        self._shift = sd * (R @ self._w)
        g = self.za + s * (z0 + self._shift / sd - self.za + self.b)
        jac = np.column_stack((np.full(len(g), s), .5 * (g - self.za)))
        fisher = n * np.exp(-g*g - _LOG2PI - log_ndtr(g) - log_ndtr(-g))
        jac0 = np.array([[s, .5*s*self.b], [0., 1.]])
        self.tilt_cov = np.linalg.inv(jac0.T @ np.diag([pa, pk]) @ jac0
                                      + jac.T @ (fisher[:, None] * jac))
        # Apply the training-to-query posterior covariance to w/sd once
        # algebraically so each new T mean costs just a cross-kernel matvec.
        v = gp.y_scale**2 * d * self._w / sd
        self._alpha, self._offset = P @ v, gp.a @ v / gp.D
        return self

    def _locations(self, U, is_train, Z=None, prefix_r=None, cache=None, linear=()):
        if is_train:
            mu, var = self.gp.train_posteriors_and_lodo()[:2]
            return mu, mu + self._shift, var
        gp = self.gp
        if Z is None:
            Z = np.atleast_2d(reml.transform_basis(U, gp.basis_type))
        if cache is None:
            cache = []
        m, v = gp.predict_z(Z, prefix_r, cache, linear=linear)
        k = cache[0][0]
        return m, m + self._offset + k @ self._alpha, v

    def _moment_nodes(self, fields, active_only):
        mg, mt, vm, h, vh = fields
        x, _ = _normal_nodes(self.moment_order)
        u = np.exp(-.5 * (h[:, None] + np.sqrt(vh)[:, None] * x))
        vg = u**2 * vm[:, None]
        g = t = ()
        if self.weights[0] or not active_only:
            zg = u * (mg - self.tau_e)[:, None]
            g = _probit_nodes(zg, vg)
        if self.weights[1] or not active_only:
            vb, cbk, vk = self.tilt_cov[0, 0], self.tilt_cov[0, 1], self.tilt_cov[1, 1]
            bk = self.b + cbk / np.sqrt(vk) * x
            s = np.exp(.5 * (self.kappa + np.sqrt(vk) * x))
            zt = u * (mt - self.tau_e)[:, None]
            gt = self.za + s * ((zt - self.za)[:, :, None] + bk)
            vt = s**2 * (vg[:, :, None] + max(0., vb - cbk*cbk / vk))
            n = self.moment_order**2
            t = _probit_nodes(gt.reshape(-1, n), vt.reshape(-1, n))
        return g, t

    def _admission(self, fields):
        mg, mt, vm, h, vh = fields
        wg, wt = self.weights
        shared = {d: _inverse_sd(h, vh, d) for d in (16, 8)} if wg and wt else None
        pg = crossing_admission(mg, h, vm, vh, 0., 0., 0., self.tau_e, self.za,
                                order=16, shared_u=shared) if wg else 0.
        pt = crossing_admission(mt, h, vm, vh, self.b, self.tilt_cov[0, 0], 0.,
                                self.tau_e, self.za, order=16, shared_u=shared) if wt else 0.
        return np.clip(wg*pg + wt*pt, 0., 1.)

    def admission_bound(self, fields):
        mg, mt, vm, h, vh = fields
        x, masses = _admission_bins(16)
        u = np.exp(-.5 * (h[:, None] + np.sqrt(vh)[:, None] * x))
        wg, wt = self.weights
        pg = (1. if wg < 1.e-12 else
              _prefix_crossing(mg, vm, u, masses, 0., 0., self.tau_e, self.za))
        pt = (1. if wt < 1.e-12 else
              _prefix_crossing(mt, vm, u, masses, self.b, self.tilt_cov[0, 0], self.tau_e, self.za))
        return np.clip(wg*pg + wt*pt, 0., 1.)

    def prefix_admission(self, U, Z, prefix_r=64, *, linear=()):
        cache = []
        mg, mt, vm = self._locations(U, False, Z, prefix_r, cache, linear)
        h, vh = self.gp.log_var_z(Z)
        return self.admission_bound((mg, mt, vm, h, vh)), (cache[0], mg, mt, h, vh)

    def finish_admission(self, cache, rows):
        gp_cache, mg, mt, h, vh = cache
        vm = self.gp.finish_variance(gp_cache, rows)
        fields = mg[rows], mt[rows], vm, h[rows], vh[rows]
        return self._admission(fields), fields

    def predict(self, U, is_train=False, second=True, *, Z=None, admission_only=False, linear=()):
        if Z is None:
            Z = self.gp.Z_train if is_train else np.atleast_2d(reml.transform_basis(U, self.gp.basis_type))
        mg, mt, vm = self._locations(U, is_train, Z, linear=linear)
        h, vh = self.gp.log_var_z(Z)
        fields = mg, mt, vm, h, vh
        pi = self._admission(fields)
        if admission_only:
            return pi, fields
        return self.from_fields(pi, fields, second)

    def poincare_bounds(self, pi, fields, active_only=True, *, cache=None):
        return self._prediction(pi, fields, _upper_variance, active_only, cache, None)

    def from_fields(self, pi, fields, second=True, *, active_only=False, cache=None, rows=None):
        return self._prediction(pi, fields, _exact_variance if second else None, active_only,
                                cache, rows)

    def _prediction(self, pi, fields, within, active_only, cache, rows):
        nodes = cache or self._moment_nodes(fields, active_only)
        experts = np.zeros((len(pi), 2))
        complements = np.zeros_like(experts)
        active = []
        for j, (block, w) in enumerate(zip(nodes, _moment_weights(self.moment_order))):
            if block and (self.weights[j] or not active_only):
                a, v, s = _node_rows(block, rows)
                right = a > 0.
                experts[:, j] = _average(np.where(right, 1.-s, s), w)
                complements[:, j] = _average(np.where(right, s, 1.-s), w)
                active.append((j, w, a, v, s, right))
        q = _average(experts, self.weights)
        other = _average(complements, self.weights)
        sbar = np.minimum(q, other)
        q = np.where(q > other, 1.-sbar, sbar)
        variance = None
        if within:
            # Total variance across the joint expert and quadrature law.
            # For a positive node use (1-qbar) - (1-q_k) directly.
            variance = np.zeros_like(q)
            for j, w, a, v, s, right in active:
                gap = np.where(right, other[:, None]-s, s-q[:, None])
                variance += self.weights[j]*_average(within(a, v, s) + gap*gap, w)
            np.minimum(variance, sbar*(1.-sbar), out=variance)
        # Only the prequential log score needs interior probabilities.
        experts = np.clip(experts, np.finfo(float).tiny, np.nextafter(1., 0.))
        zeta = np.where(q > .5, -1., 1.) * ndtri(sbar)
        return TailPrediction(pi, q, variance, experts, zeta, sbar, fields,
                              () if within is _exact_variance else nodes)

    def crossing_correlation(self, U):
        """Training-by-query correlation of z+b, preserving endpoint identities.

        For u=exp(-h/2), E[u_i u_j] = E[u_i] E[u_j] exp(C_h,ij/4).
        Each site's margin is divided by E[u_i] for numerical scaling.
        """
        gp = self.gp
        Z = np.atleast_2d(reml.transform_basis(U, gp.basis_type))
        H, Hq = gp._features(gp.Z_train), gp._features(Z)
        Ch = H @ gp.cov_beta_eta @ Hq.T
        Cmu = gp.posterior_cov(U)
        mg, mt, vm = self._locations(None, True)
        qg, qt, vq = self._locations(U, False)
        hq, vhq = gp.predict_log_var(U)
        vh = np.maximum(np.sum((H @ gp.cov_beta_eta) * H, axis=1), 1.e-8)
        a = np.exp(.5 * self._h - .125 * vh)
        aq = np.exp(.5 * hq - .125 * vhq)
        wg, wt = self.weights
        dg, dt = mg - self.tau_e, mt - self.tau_e
        eg, et = qg - self.tau_e, qt - self.tau_e
        shift = mt - mg + self.b * a
        shiftq = qt - qg + self.b * aq
        vb = self.tilt_cov[0, 0]
        cov = (np.exp(.25 * Ch) * Cmu + np.expm1(.25 * Ch)
               * (wg * np.outer(dg, eg) + wt * np.outer(dt, et))
               + wt * vb * np.outer(a, aq) + wg * wt * np.outer(shift, shiftq))
        def variance(v, vh, g, t, u, diff):
            return (np.exp(.25*vh) * v + np.expm1(.25*vh) * (wg*g*g + wt*t*t)
                    + wt * vb * u*u + wg * wt * diff*diff)
        vl = variance(vm, vh, dg, dt, a, shift)
        vr = variance(vq, vhq, eg, et, aq, shiftq)
        return np.clip(cov / np.sqrt(np.outer(vl, vr)), -1., 1.)


# Exact compressed-design REML, with the same optimization objectives, bounds
# and model-selection decisions as woodbury_reml. Each fit owns its buffers.
class _REMLWork:
    def __init__(self, ybar):
        m = len(ybar)
        self.factor = np.empty((m, m), order="F")
        self.ones = np.ones(m)
        self.rhs = np.column_stack((self.ones, ybar))

    @cached_property
    def projections(self):
        return np.empty(self.factor.shape), np.empty(self.factor.shape)

    @cached_property
    def kernel_matrices(self):
        # SYRK writes only one triangle. Keep the unused half zero across trials.
        return (np.zeros(self.factor.shape, order="F"),
                *(np.empty(self.factor.shape) for _ in range(3)))

    def cholesky(self, K, lam, jitter):
        C = self.factor
        # K is symmetric. Transfer contiguous rows directly to LAPACK columns.
        C.T[:] = K
        C.T.ravel()[::len(K)+1] += lam + jitter
        L, info = dpotrf(C, lower=1, overwrite_a=1)
        if info:
            # Retry from the original covariance with the parent's jitter rule.
            C.T[:] = K
            C.T.ravel()[::len(K)+1] += lam + jitter
            L = np.asfortranarray(reml._cholesky_safe(C))
        return L


_TILE = 64
_BELOW_DIAGONAL = np.tri(_TILE, k=-1, dtype=bool)


def _matern_terms(r2, gram, exp_term, sf):
    """Convert a distance block starting on the diagonal to Matern terms."""
    np.maximum(r2, 0., out=r2)
    np.add(r2, 1.e-30, out=gram)
    np.sqrt(gram, out=gram)
    np.fill_diagonal(gram, 0.)
    gram *= reml.SQRT5
    np.negative(gram, out=exp_term)
    np.exp(exp_term, out=exp_term)
    gram += 1.
    r2 *= reml.FIVE_THIRDS
    r2 += gram
    r2 *= exp_term
    gram *= -sf * (5./6.)
    gram *= exp_term


def _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center, K_lin=None, *, work=None):
    sf, slin = np.exp(log_sf2), np.exp(log_slin2)
    phi = np.exp(log_phi)
    Zw = Z * np.sqrt(phi)
    sq = np.sum(Zw * Zw, axis=1)
    if work is None:
        half = np.zeros((len(Z), len(Z)), order="F")
        gram, r2, exp_term = (np.empty((len(Z), len(Z))) for _ in range(3))
    else:
        half, gram, r2, exp_term = work.kernel_matrices
    half = dsyrk(2., Zw, trans=0, lower=1, c=half, overwrite_c=1)
    m = len(Z)
    if work is None or m < 192:
        np.add(half, half.T, out=gram)
        gram.ravel()[::m+1] *= .5
        np.add(sq[:, None], sq[None, :], out=r2)
        r2 -= gram
        _matern_terms(r2, gram, exp_term, sf)
    else:
        # The Cholesky and GLS buffers are free until the next solve.
        # Read contiguous strips of the SYRK triangle. Only diagonal
        # blocks duplicate work, with no gather over triangular indices.
        buffers = [a.ravel() for a in (work.factor.T, *work.projections)]
        for start in range(0, m, _TILE):
            stop = min(start + _TILE, m)
            n = stop - start
            rows = slice(start, stop)
            g, r, e = (a[:n*(m-start)].reshape(n, m-start) for a in buffers)
            np.add(sq[rows, None], sq[start:], out=r)
            r -= half.T[rows, start:]
            _matern_terms(r, g, e, sf)
            for dest, tile in ((gram, g), (r2, r)):
                dest[rows, start:] = tile
                np.copyto(dest[rows, rows], tile[:, :n].T, where=_BELOW_DIAGONAL[:n, :n])
                dest[stop:, rows] = tile[:, n:].T
    if K_lin is None:
        Zc = Z - z_center
        K_lin = (Zc @ Zc.T) / max(Z.shape[1], 1)
    np.multiply(r2, sf, out=exp_term)
    linear = np.multiply(slin, K_lin, out=work.factor.T if work is not None else None)
    exp_term += linear
    return exp_term, r2, K_lin, gram, phi


def _inv_lower(L):
    inv, info = dtrtri(L, lower=1, overwrite_c=1)
    if info:
        raise np.linalg.LinAlgError("Singular REML Cholesky factor")
    return inv


def _reml_fast_diag(K, n_arr, ybar, sse, eta, jitter=1.e-6, *, work=None):
    """diag(C^-1) is the vector of squared column norms of L^-1."""
    if work is None:
        work = _REMLWork(ybar)
    lam = np.exp(eta) / n_arr
    L = work.cholesky(K, lam, jitter)
    logdet = 2. * np.log(L.diagonal()).sum()
    v1, vy = solve_triangular(L, work.rhs, lower=True, check_finite=False).T
    denom = max(float(v1 @ v1), 1.e-12)
    beta0 = float(v1 @ vy) / denom
    residual = vy - beta0 * v1
    quad = residual @ residual
    Py, Ci1 = solve_triangular(L, np.column_stack((residual, v1)), lower=True,
                               trans=1, check_finite=False).T
    inv = _inv_lower(L)
    work.inv, work.logdet = inv, logdet
    diag = np.einsum("ij,ij->j", inv, inv)
    diag -= (Ci1 * Ci1) / denom
    np.maximum(diag, 1.e-12, out=diag)
    pe = np.sum((n_arr - 1.) * eta + sse * np.exp(-eta))
    return -.5 * (pe + logdet + np.log(denom) + quad), diag, Py, lam, beta0


def _reml_primitives(K, n_arr, ybar, sse, eta, jitter=1.e-6, *, work=None, gradient=False):
    """Full GLS projection. A kernel trial can consume its Cholesky buffer."""
    trial = work is not None
    if not trial:
        work = _REMLWork(ybar)
    lam = np.exp(eta) / n_arr
    L = work.cholesky(K, lam, jitter)
    logdet = 2. * np.log(L.diagonal()).sum()
    lower, info = dpotri(L, lower=1, overwrite_c=trial)
    if info:
        raise np.linalg.LinAlgError("Singular REML covariance")
    if gradient:
        # The line search only needs P - (Py)(Py)^T. Update the LAPACK
        # triangle twice and mirror once, after the two symmetric matvecs.
        Ci1 = dsymv(1., lower, work.ones, lower=1)
        denom = max(float(work.ones @ Ci1), 1.e-12)
        dsyr(-1. / denom, Ci1, a=lower, lower=1, overwrite_a=1)
        Py = dsymv(1., lower, ybar, lower=1)
        dsyr(-1., Py, a=lower, lower=1, overwrite_a=1)
        W = work.projections[0]
        np.add(lower.T, lower, out=W)
        W.ravel()[::len(ybar)+1] *= .5
        pe = np.sum((n_arr - 1.) * eta + sse * np.exp(-eta))
        return -.5 * (pe + logdet + np.log(denom) + ybar @ Py), W, lam
    result = _gls_projection(lower, n_arr, ybar, sse, eta, lam, logdet, work)
    return (*result, (None if trial else L, True))


def _gls_projection(lower, n_arr, ybar, sse, eta, lam, logdet, work):
    # dpotrf(clean=1) zeros the unused half. Mirror, counting the diagonal once.
    C_inv, P = work.projections
    np.add(lower.T, lower, out=C_inv)
    C_inv.ravel()[::len(ybar)+1] *= .5
    Ci1 = C_inv @ work.ones
    denom = max(float(work.ones @ Ci1), 1.e-12)
    beta0 = float(Ci1 @ ybar) / denom
    np.multiply.outer(Ci1, Ci1, out=P)
    P /= denom
    np.subtract(C_inv, P, out=P)
    Py = P @ ybar
    pe = np.sum((n_arr - 1.) * eta + sse * np.exp(-eta))
    ell = -.5 * (pe + logdet + np.log(denom) + ybar @ Py)
    return ell, P, Py, C_inv, lam, beta0


def _fit_kernel_reml(Z, n_arr, ybar_std, sse_std, eta_fixed, z_center,
                     warm_params=None, maxiter=35, *, work=None):
    """Parent's isotropic anchor and penalized ARD fit with constant linear kernel."""
    m, d = Z.shape
    fit_eta = eta_fixed is None
    bounds = [(-5.5, 4.), (-8.5, 3.)] + [(-9., 3.5)] * d
    if fit_eta:
        bounds.append((-7.5, 2.5))
    center_phi = -.5 * np.log(max(d, 2))
    Z = np.ascontiguousarray(Z)
    Zc = Z - z_center
    K_lin = (Zc @ Zc.T) / max(d, 1)
    Z2 = Z * Z
    WZ = np.empty_like(Z)
    if work is None:
        work = _REMLWork(ybar_std)
    last = None

    def kernel(sf, sl, lp):
        nonlocal last
        if last is None or sf != last[0] or sl != last[1] or not np.array_equal(lp, last[2]):
            work.K, matern, _, deriv, phi = _matern52_and_derivs(
                Z, sf, sl, lp, z_center, K_lin, work=work)
            last = sf, sl, lp.copy(), matern, deriv, phi
        return work.K, *last[3:]

    def evaluate(sf, sl, lp, eta):
        K = kernel(sf, sl, lp)[0]
        work.selected_eta = eta
        work.selected = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta, work=work)
        return work.selected[0]

    def obj_and_grad(params, isotropic=False):
        sf, sl = params[:2]
        lp = np.full(d, params[2]) if isotropic else params[2:2+d]
        eta = np.full(m, params[-1]) if fit_eta else eta_fixed
        K, matern, deriv, phi = kernel(sf, sl, lp)
        try:
            # Preserve the small-design line search; all larger fits reuse
            # the LAPACK buffer, including joint and cold-start fits.
            args = K, n_arr, ybar_std, sse_std, eta
            if m <= 64:
                ell, P, Py, _, lam, _, _ = reml._reml_primitives(*args)
                W = work.projections[0]
                np.multiply.outer(Py, Py, out=W)
                np.subtract(P, W, out=W)
            else:
                ell, W, lam = _reml_primitives(*args, work=work, gradient=True)
        except np.linalg.LinAlgError:
            return 1.e9, np.zeros_like(params)
        # W is the negative score matrix. Read each kernel directly as a
        # contiguous BLAS dot, keeping K intact for the variance fit.
        grad = np.empty_like(params)
        grad[0] = -.5 * np.exp(sf) * float(np.vdot(W, matern))
        grad[1] = -.5 * np.exp(sl) * float(np.vdot(W, K_lin))
        if fit_eta:
            grad[-1] = np.sum(.5 * (sse_std * np.exp(-eta) - (n_arr - 1.))
                              - .5 * lam * W.diagonal())
        W *= deriv
        np.matmul(W, Z, out=WZ)
        np.multiply(WZ, Z, out=WZ)
        d_tr = 2. * WZ.sum(axis=0) - 2. * (W.sum(axis=1) @ Z2)
        if isotropic:
            grad[2] = np.sum(.5 * phi * d_tr)
        else:
            grad[2:2+d] = .5 * phi * d_tr
        grad[0] -= sf / 9.
        grad[1] -= (sl + 2.5) / 12.25
        if isotropic:
            diff = params[2] + .5*np.log(d)
            grad[2] -= diff / 6.25
            prior = -.5 * ((sf / 3.)**2 + ((sl + 2.5) / 3.5)**2 + (diff / 2.5)**2)
            return -(ell + prior), -grad
        prior = -.08 * np.sum(np.log1p(phi / .15)) - .015 * np.sum((lp - center_phi)**2)
        amplitude = -.5 * ((sf / 3.)**2 + ((sl + 2.5) / 3.5)**2)
        grad[2:2+d] += -.08 * (phi / (.15 + phi)) - .03 * (lp - center_phi)
        return -(ell + prior + amplitude), -grad

    if (warm_params is not None and len(warm_params) == d + 2 + fit_eta
            and np.max(warm_params[2:2+d]) >= -5.5):
        x0 = warm_params.copy()
        best = None
    else:
        # Keep the parent's isotropic warm start and fallback. It shares the
        # projection and gradient with ARD, summing the length-scale terms.
        init = list(np.log([.8, .05, max(.5 / np.sqrt(d), .08)]))
        iso_bounds = [(-5., 3.5), (-8., 2.5), (-6., 3.)]
        if fit_eta:
            df, ss = (n_arr - 1.).sum(), sse_std.sum()
            init.append(np.clip(np.log(ss / df), -6.5, .5) if df >= 2. and ss > 1.e-8
                        else np.log(.15))
            iso_bounds.append((-7.5, 2.))
        iso = minimize(obj_and_grad, init, args=(True,), method="L-BFGS-B", jac=True,
                       bounds=iso_bounds, options={"maxiter": 25, "ftol": 1.e-6}).x
        sf, sl, lp = iso[0], iso[1], np.full(d, iso[2])
        eta0 = float(iso[-1]) if fit_eta else float(np.mean(eta_fixed))
        eta = np.full(m, eta0) if fit_eta else eta_fixed
        ell = evaluate(sf, sl, lp, eta)
        x0 = np.r_[sf, sl, lp, [eta0] if fit_eta else []]
        best = sf, sl, lp, eta0, ell

    p = minimize(obj_and_grad, x0, method="L-BFGS-B", jac=True, bounds=bounds,
                 options={"maxiter": maxiter, "ftol": 1.e-6}).x
    eta0 = float(p[-1]) if fit_eta else float(np.mean(eta_fixed))
    eta = np.full(m, eta0) if fit_eta else eta_fixed
    ell = evaluate(p[0], p[1], p[2:2+d], eta)
    if best is not None and ell <= best[-1]:
        evaluate(*best[:3], np.full(m, best[3]) if fit_eta else eta_fixed)
        return best
    return float(p[0]), float(p[1]), p[2:2+d].copy(), eta0, ell


def _fit_var_given_kernel(K, n_arr, ybar_std, sse_std, Psi_s, sel_cols, beta_init,
                          eta_bounds, ridge_gamma=.15, maxiter=20):
    """Fit the variance coefficients while reusing the kernel and LAPACK workspace."""
    work = _REMLWork(ybar_std)
    H = np.column_stack((work.ones, Psi_s[:, sel_cols]))
    bounds = [eta_bounds] + [(-2.8, 2.8)] * len(sel_cols)
    last = None

    def evaluate(beta):
        eta = np.clip(H @ beta, *eta_bounds)
        ell, diag, Py, lam, beta0 = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta, work=work)
        return beta.copy(), ell, eta, diag, Py, lam, beta0

    def obj_and_grad(beta):
        nonlocal last
        try:
            last = evaluate(beta)
        except np.linalg.LinAlgError:
            return 1.e9, np.zeros_like(beta)
        _, ell, eta, diag, Py, lam, _ = last
        g_eta = .5 * (sse_std * np.exp(-eta) - (n_arr - 1.)) + .5 * lam * (Py * Py - diag)
        grad = H.T @ g_eta
        grad[1:] -= ridge_gamma * beta[1:]
        return -(ell - .5 * ridge_gamma * np.sum(beta[1:]**2)), -grad

    beta = minimize(obj_and_grad, beta_init, method="L-BFGS-B", jac=True, bounds=bounds,
                    options={"maxiter": maxiter, "ftol": 1.e-6}).x
    return last if last is not None and np.array_equal(last[0], beta) else evaluate(beta)


def fit_woodbury_reml_model(u_train, n_arr, ybar, sse, basis_type="box",
                            use_heteroscedastic=True, max_var_terms=8, ebic_gamma=.50,
                            warm_state=None, c_kappa_cap=2.):
    """Exact parent fitting calendar, support search and sandwich covariance."""
    m, d = u_train.shape
    Z = reml.transform_basis(u_train, basis_type)
    center = Z.mean(axis=0)
    shift = float(ybar.mean())
    scale = max(float(ybar.std()), 1.e-6)
    y, ss = (ybar - shift) / scale, sse / (scale**2)
    psi = reml.build_variance_features(Z, basis_type)
    mean, std = psi.mean(axis=0), psi.std(axis=0)
    std = np.where(std > 1.e-8, std, 1.)
    features = (psi - mean) / std
    ncol = features.shape[1]
    warm = warm_state if warm_state and warm_state.get("basis_type") == basis_type else {}
    warm_hom = warm.get("hom_params")
    previous = [c for c in warm.get("sel_var_cols", []) if 0 <= c < ncol]
    work = _REMLWork(y)

    def homoscedastic(iterations):
        sf, sl, lp, eta0, ell = _fit_kernel_reml(Z, n_arr, y, ss, None, center,
                                                warm_hom, iterations, work=work)
        bounds = max(eta0 - 2.5, -7.5), min(eta0 + 2.5, 2.5)
        return sf, sl, lp, np.array([eta0]), bounds, ell

    sf, sl, lp, beta, bounds, hom = homoscedastic(35)
    eta = work.selected_eta
    cols = []
    df = float(np.sum(n_arr - 1.))
    noiseless = df >= 4. and np.sum(ss) / df <= 1.e-8
    if use_heteroscedastic and not noiseless and m >= max(18, min(2*d, 48)):
        ell, diag, Py, lam, _ = work.selected
        residual = np.clip(Py / np.sqrt(diag), -6., 6.)
        kappa = np.clip(.5 * (np.mean(residual**4) - 1.), 1., c_kappa_cap)
        penalty = kappa * (np.log(max(n_arr.sum(), 2.)) + 2. * ebic_gamma * np.log(max(ncol, 2)))
        best = -2. * ell

        def try_support(proposed, initial, iterations, *, min_gain=0., backward=False):
            nonlocal best, cols, beta, eta, diag, Py, lam
            fit = _fit_var_given_kernel(work.K, n_arr, y, ss, features, proposed, initial,
                                        bounds, maxiter=iterations)
            ebic = -2. * fit[1] + len(proposed) * penalty
            # Warm pass uses strict improvement; forward and backward retain
            # the parent's asymmetric 1e-4 acceptance tolerances.
            accepted = ebic <= best + 1.e-4 if backward else ebic < best - min_gain
            if accepted:
                best, cols = ebic, proposed
                beta, _, eta, diag, Py, lam, _ = fit
            return accepted

        if previous:
            try_support(previous, np.r_[eta[0], np.zeros(len(previous))], 20)
        while len(cols) < max_var_terms:
            robust = np.minimum((Py * Py) / diag, 9.) * diag
            g_eta = .5 * (ss * np.exp(-eta) - (n_arr - 1.)) + .5 * lam * (robust - diag)
            h_diag = .5 * (n_arr - 1.) + .5 * (lam * diag)**2
            num = features.T @ g_eta
            den = (features * features).T @ np.maximum(h_diag, 1.e-8)
            scores = (num * num) / np.maximum(den, 1.e-8)
            scores[cols] = -1.
            j = int(np.argmax(scores))
            if scores[j] < .30 * penalty or not try_support(cols + [j], np.append(beta, 0.), 18, min_gain=1.e-4):
                break
        while cols:
            for j in range(len(cols)):
                if try_support(cols[:j] + cols[j+1:], np.delete(beta, 1+j), 15, backward=True):
                    break
            else:
                break
        if cols:
            sf, sl, lp, _, _ = _fit_kernel_reml(
                Z, n_arr, y, ss, eta, center, np.r_[sf, sl, lp], 25, work=work)
            beta, ell, eta, _, _, _, _ = _fit_var_given_kernel(
                work.K, n_arr, y, ss, features, cols, beta, bounds)
            if -2. * ell + len(cols) * penalty >= -2. * hom:
                sf, sl, lp, beta, bounds, hom = homoscedastic(20)
                cols, eta = [], work.selected_eta

    # DPOTRI = DTRTRI followed by DLAUUM. Reuse the selected inverse when
    # eta is unchanged, otherwise factor the final covariance exactly once.
    if np.array_equal(eta, work.selected_eta):
        L_inv, logdet, lam = work.inv, work.logdet, work.selected[3]
    else:
        lam = np.exp(eta) / n_arr
        L = work.cholesky(work.K, lam, 1.e-6)
        logdet = 2. * np.log(L.diagonal()).sum()
        L_inv = _inv_lower(L)
    lower, info = dlauum(L_inv, lower=1)
    if info:
        raise np.linalg.LinAlgError("Invalid REML inverse factor")
    ell, P, Py, C_inv, lam, beta0 = _gls_projection(
        lower, n_arr, y, ss, eta, lam, logdet, work)
    diag = np.maximum(P.diagonal(), 1.e-12)
    residual = np.clip(Py / np.sqrt(diag), -4.5, 4.5)
    kappa = float(np.clip(.5 * (np.mean(residual**4) - 1.), 1., 3.))
    ones = work.ones
    H = np.column_stack((ones, features[:, cols]))
    cov = _variance_covariance(P, lam, n_arr, H, kappa)
    Ci1 = C_inv @ ones
    return reml.WoodburyREMLModel(
        basis_type=basis_type, dim=d, y_shift=shift, y_scale=scale, Z_train=Z, z_center=center,
        n_arr=n_arr.copy(), ybar_std=y, sse_std=ss, log_sf2=sf, log_slin2=sl, log_phi=lp,
        psi_mean=mean, psi_std=std, sel_var_cols=cols, beta_eta=beta, cov_beta_eta=cov,
        eta_std_train=eta, eta_bounds=bounds, beta0=beta0, P_diag=diag, Py=Py, L_inv=L_inv,
        C_inv_1=Ci1, denom_1=max(float(ones @ Ci1), 1.e-12), ell_reml=ell, ell_reml_hom=hom,
        c_kappa=kappa)


fast_fit_woodbury_reml_model = fit_woodbury_reml_model


def select_basis_by_reml_evidence(u_train, n_arr, Ybar, SSE, use_heteroscedastic=True,
                                  allow_spectral=True, bayes_factor_nats=2.,
                                  warm_states=None, sobolev_eval_count=None):
    """Test Sobolev order on the frozen Sobol subset before comparing ARD evidence."""
    m, d = u_train.shape

    def fit(basis):
        warm = warm_states.get(basis) if warm_states else None
        return [fit_woodbury_reml_model(
            u_train, n_arr, Ybar[:, k], SSE[:, k], basis, use_heteroscedastic,
            warm_state=warm[k] if warm else None, c_kappa_cap=4.5 if k < 2 else 2.)
            for k in range(3)]

    box = fit("box")
    if not allow_spectral or d < 8:
        return "box", box, 0.
    j = sobolev_eval_count if sobolev_eval_count is not None and 18 <= sobolev_eval_count <= m else m
    gain = sum(reml._sobolev_spectral_lrt(u_train[:j], n_arr[:j], Ybar[:j, k], SSE[:j, k])
               for k in range(3))
    threshold = 1.5 * np.log(max(j, 4))
    if gain <= threshold:
        return "box", box, float(gain - threshold)
    spectral = fit("spectral")
    delta = float(sum(g.ell_reml_hom for g in spectral) - sum(g.ell_reml_hom for g in box))
    if delta > bayes_factor_nats:
        return "spectral", spectral, delta
    return "box", box, delta
