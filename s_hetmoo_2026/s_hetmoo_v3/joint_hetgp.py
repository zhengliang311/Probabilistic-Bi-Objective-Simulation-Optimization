"""Compressed universal kriging with a Fisher–Laplace GP for log noise variance."""

from dataclasses import dataclass

import numpy as np
from scipy.fft import dct
from scipy.linalg import cholesky, cho_solve, solve_triangular
from scipy.linalg.blas import dtrmm
from scipy.linalg.lapack import dpotri, dtrtri
from scipy.optimize import minimize, minimize_scalar
from scipy.spatial.distance import cdist


def transform_basis(U, basis):
    U = np.asarray(U, dtype=float)
    return U if basis == "box" else dct(U - 0.5, type=2, norm="ortho")


def _radius(A, B, phi):
    scale = phi * np.sqrt(5.)
    return cdist(A * scale, B * scale)


def matern52(A, B, phi):
    r = _radius(A, B, phi)
    k = r * r
    k *= 1/3
    k += r
    k += 1
    np.negative(r, out=r)
    k *= np.exp(r, out=r)
    return k


def _factor(K, noise):
    C = K.copy(order="F")
    C.flat[::len(C) + 1] += noise
    return cholesky(C, lower=True, overwrite_a=True, check_finite=False)


def _likelihood(n, sse, eta, logdet, denom, quad):
    # The orthogonal contrast transform contributes log(n_i) per design.
    pe = ((n - 1) @ eta + sse @ np.exp(-eta) + np.log(n).sum())
    return -0.5 * (pe + logdet + np.log(denom) + quad)


def reml_value_gradient(theta, Z, n, ybar, sse, eta, jitter=0.):
    """Return REML and derivatives in log kernel parameters and site log variances.

    Only the universal Gaussian normalizing constant is omitted. With r = sqrt(5)
    times the ARD distance, dK/d log phi_j is proportional to (Z_ij-Z_lj)^2.
    A graph Laplacian contraction avoids an m by m by d derivative tensor.
    """
    sf, sl, *weights = np.exp(theta)
    phi = np.asarray(weights)
    X = Z - Z.mean(axis=0)
    r = _radius(X, X, phi)
    e = sf * np.exp(-r)
    radial = (1 + r + r*r/3) * e
    linear = (sl / X.shape[1]) * (X @ X.T)
    lam = np.exp(eta) / n
    L = _factor(radial + linear, lam + jitter)
    logdet = 2 * np.log(L.diagonal()).sum()
    tri, _ = dpotri(L, lower=True, overwrite_c=True)
    P = tri + tri.T
    np.fill_diagonal(P, tri.diagonal())
    h = P.sum(axis=0)
    denom = h.sum()
    y = ybar - (h @ ybar) / denom
    a = P @ y
    ell = _likelihood(n, sse, eta, logdet, denom, y @ a)
    P -= np.outer(h / denom, h)
    D = 0.5 * (np.outer(a, a) - P)
    g_eta = D.diagonal() * lam + 0.5 * (sse * np.exp(-eta) - n + 1)
    g_sf = np.einsum("ij,ij", D, radial)
    g_sl = np.einsum("ij,ij", D, linear)
    D *= (1 + r) * e
    lap_x = D.sum(axis=1)[:, None] * X - D @ X
    g_phi = -(10/3) * phi**2 * np.sum(X * lap_x, axis=0)
    return ell, np.r_[g_sf, g_sl, g_phi], g_eta


def variance_likelihood(eta, n, sse, residual, v_mean):
    """Coupled pure-error and frozen LOO likelihood, score and Fisher diagonal."""
    noise = np.exp(eta) / n
    v = noise + v_mean
    gamma = noise / v
    pe = sse * np.exp(-eta)
    ratio = residual**2 / v
    ll = -0.5 * np.sum((n - 1)*eta + pe + np.log(v) + ratio)
    g = 0.5 * (pe - (n - 1) + gamma * (ratio - 1))
    return ll, g, 0.5 * (n - 1 + gamma**2)


@dataclass
class VarianceGP:
    eta0: float
    tau2: float
    psi: np.ndarray
    eta: np.ndarray
    evidence: float
    alpha: np.ndarray | None = None
    sqrt_w: np.ndarray | None = None
    L: np.ndarray | None = None
    K: np.ndarray | None = None


def _fisher_factor(K, w):
    B = K * w
    B *= w[:, None]
    B.flat[::len(K) + 1] += 1
    return cholesky(B.T, lower=True, overwrite_a=True, check_finite=False)


def laplace_variance(K, eta0, psi, data, start=None):
    """Damped Fisher scoring in dual coordinates, including singular GP priors."""
    a = np.zeros(len(K)) if start is None else start.copy()
    u = K @ a
    ll, g, W = variance_likelihood(eta0 + u, *data)
    for _ in range(10):
        w = np.sqrt(W)
        L = _fisher_factor(K, w)
        b = g + W * u
        step = b - w * cho_solve((L, True), w * (K @ b), check_finite=False) - a
        du = K @ step
        if np.max(np.abs(du)) < 1e-9:
            break
        prev = ll - 0.5 * (u @ a)
        rate = 1.
        while rate > np.finfo(float).eps:
            v, h = u + rate * du, a + rate * step
            if np.max(np.abs(eta0 + v)) >= np.log(np.finfo(float).max):
                rate *= 0.5
                continue
            val, grad, weight = variance_likelihood(eta0 + v, *data)
            if val - 0.5 * (v @ h) >= prev:
                u, a, ll, g, W = v, h, val, grad, weight
                break
            rate *= 0.5
        if np.max(np.abs(rate * du)) < 1e-9:
            break
    w = np.sqrt(W)
    L = _fisher_factor(K, w)
    evidence = ll - 0.5 * (u @ a) - np.log(L.diagonal()).sum()
    return VarianceGP(eta0, K[0, 0], psi, eta0 + u, evidence, a, w, L, K)


def _variance_relevance(Z, g, W):
    """One-pass association with linear and quadratic contrasts, independent of f."""
    w = W / W.sum()
    x = Z - w @ Z
    q = x*x - w @ (x*x)
    energy = np.zeros(Z.shape[1])
    for feat in (x, q):
        den = W @ (feat*feat)
        energy += np.divide((g @ feat)**2, den, out=np.zeros_like(den), where=den > 0)
    # Combined marginal associations determine relative inverse length scales.
    return np.sqrt(6.) * energy / max(np.linalg.norm(energy), np.finfo(float).eps)


def _fit_variance(Z, data, hetero, floor):
    n, sse, r, vm = data
    lo = np.log(floor)
    hi = np.log(max(floor, np.max(n * r**2), np.max(sse / np.maximum(n - 1, 1))))
    null = minimize_scalar(lambda e: -variance_likelihood(e, *data)[0],
                           bounds=(lo, hi), method="bounded", options={"xatol": 1e-9})
    eta0 = null.x
    ll, g, W = variance_likelihood(eta0, *data)
    best = VarianceGP(eta0, 0., np.zeros(Z.shape[1]), np.full(len(Z), eta0), ll)
    if not hetero or hi == lo:
        return best
    psi = _variance_relevance(Z, g, W)
    K = matern52(Z, Z, psi)
    # Discrete empirical Bayes on log amplitude. The null and the entire
    # alternative have equal prior mass. The grid spans half to two log units.
    amplitudes = np.array([0.25, 1., 4.])
    prior = np.exp(-0.5 * (np.log(amplitudes) / 2)**2)
    # A weak log-normal prior around the isotropic inverse range makes
    # evidence pay for data-dependent spatial concentration of the screen.
    spread = np.log(psi[psi > 0] / np.sqrt(6/Z.shape[1]))
    score = ll + 0.5 * np.sum((spread / 2)**2)
    for amp, lp in zip(amplitudes, np.log(prior / prior.sum())):
        model = laplace_variance(amp*K, eta0, psi, data)
        if model.evidence + lp > score:
            best, score = model, model.evidence + lp
    return best


@dataclass
class JointHetGP:
    """One response, in physical units. The intercept is integrated out."""

    basis: str
    Z: np.ndarray
    n: np.ndarray
    ybar: np.ndarray
    theta: np.ndarray
    center: np.ndarray
    variance: VarianceGP
    jitter: float
    inv_l: np.ndarray
    beta: float
    py: np.ndarray
    pdiag: np.ndarray
    h: np.ndarray
    denom: float
    ell_reml: float
    K: np.ndarray

    @property
    def phi(self):
        return np.exp(self.theta[2:])

    @property
    def tau_eta(self):
        return np.sqrt(self.variance.tau2)

    @classmethod
    def fit(cls, U, n, ybar, sse, basis="box", use_heteroscedastic=True, previous=None):
        Z = transform_basis(U, basis)
        n, ybar, sse = (np.asarray(a, dtype=float) for a in (n, ybar, sse))
        d = Z.shape[1]
        scale = max(ybar.var(), sse.sum() / n.sum(), 1e-8)
        jitter = scale * 1e-12
        df = (n - 1).sum()
        floor = 1e-8 if df and sse.max() == 0 else scale * 1e-10
        if previous is None:
            theta = np.log(np.r_[scale, scale, np.full(d, np.sqrt(6/d))])
            eta = np.full(len(n), np.log(max(sse.sum()/df if df else scale, floor)))
        else:
            theta = previous.theta
            eta = previous._extend_eta(Z)

        def objective(p):
            level = eta + p[-1]
            ell, grad, ge = reml_value_gradient(p[:-1], Z, n, ybar, sse, level, jitter)
            # Weak log-normal shrinkage keeps warm starts identifiable after
            # short initial designs. The prior median gives unit expected
            # squared ARD distance for two uniform points in the unit box.
            shift = p[2:-1] - np.log(np.sqrt(6/d))
            grad[2:] -= shift / 4
            return -ell + (shift @ shift) / 8, -np.r_[grad, ge.sum()]

        bounds = [(np.log(scale)-20, np.log(scale)+12)]*2 + [(-12., 4.)]*d
        bounds.append((np.log(floor) - eta.min(), np.log(max(floor, scale)*n.sum()) - eta.min()))
        opt = minimize(objective, np.r_[theta, 0.], jac=True, method="L-BFGS-B",
                       bounds=bounds, options={"maxiter": 35 if previous is None else 12})
        theta = opt.x[:-1]
        eta = eta + opt.x[-1]
        center = Z.mean(0)
        init = VarianceGP(eta.mean(), 0., np.zeros(d), eta, 0.)
        first = _condition(basis, Z, n, ybar, sse, theta, center, init, jitter)
        data = first._loo_data(sse)
        if not sse.any() and (df or np.max(np.abs(data[2])) < 1e-10):
            # With exact replicate agreement the pure-error optimum is at
            # zero, even when the unknown deterministic mean has LOO error.
            level = np.log(1e-8)
            var = VarianceGP(level, 0., np.zeros(d), np.full(len(n), level),
                             variance_likelihood(level, *data)[0])
        else:
            var = _fit_variance(Z, data, use_heteroscedastic, floor)
        return _condition(basis, Z, n, ybar, sse, theta, center, var, jitter, K=first.K)

    def _extend_eta(self, Z):
        m = len(self.Z)
        if len(Z) >= m and np.array_equal(self.Z, Z[:m]):
            if m == len(Z):
                return self.variance.eta
            return np.r_[self.variance.eta, self._log_var(Z[m:], False)[0]]
        return self._log_var(Z, False)[0]

    def _loo_data(self, sse):
        r = self.py / self.pdiag
        vm = np.maximum(1/self.pdiag - np.exp(self.variance.eta)/self.n, 0.)
        return self.n, sse, r, vm

    def predict_mean(self, U):
        Z = transform_basis(np.atleast_2d(U), self.basis)
        k, diag = _kernel(Z, self.Z, self.theta, self.center)
        mu = self.beta + k @ self.py
        diag += (1 - k @ self.h)**2 / self.denom
        v = dtrmm(1., self.inv_l, k.T, lower=True, overwrite_b=True)
        return mu, np.maximum(diag - np.einsum("ij,ij->j", v, v), 0.)

    def _log_var(self, Z, uncertainty):
        var = self.variance
        if var.tau2 == 0:
            return np.full(len(Z), var.eta0), np.zeros(len(Z))
        k = var.tau2 * matern52(Z, self.Z, var.psi)
        eta = var.eta0 + k @ var.alpha
        if not uncertainty:
            return eta, None
        k *= var.sqrt_w
        v = solve_triangular(var.L, k.T, lower=True, check_finite=False, overwrite_b=True)
        return eta, np.maximum(var.tau2 - np.einsum("ij,ij->j", v, v), 0.)

    def predict_log_var(self, U, uncertainty=True):
        return self._log_var(transform_basis(np.atleast_2d(U), self.basis), uncertainty)

    def train_log_variance_uncertainty(self):
        """Use W^(1/2) V W^(1/2) = I - B^(-1) at the training sites."""
        v = self.variance
        if v.tau2 == 0:
            return np.zeros(len(self.n))
        inv, _ = dtrtri(v.L, lower=True)
        return np.maximum(1 - np.einsum("ij,ij->j", inv, inv), 0.) / v.sqrt_w**2

    def train_posteriors_and_lodo(self, y_flat=None):
        """Return site posteriors or delete one draw at a time at fixed noise.

        Design contrasts contribute (1-1/n)/sigma^2 to each full precision
        diagonal. This avoids subtracting nearly equal predictive variances.
        """
        sig2 = np.exp(self.variance.eta)
        if y_flat is None:
            lam = sig2 / self.n + self.jitter
            return self.ybar - lam*self.py, np.maximum(lam*(1-lam*self.pdiag), 0.), sig2
        i = np.repeat(np.arange(len(self.n)), self.n.astype(int))
        diag = (1 - 1/self.n)/sig2 + self.pdiag/self.n**2
        py = self.py[i]/self.n[i] + (y_flat - self.ybar[i])/sig2[i]
        return y_flat - py/diag[i], np.maximum(1/diag[i] - sig2[i], 0.), sig2[i]


def _kernel(A, B, theta, center):
    sf, sl = np.exp(theta[:2])
    sl /= A.shape[1]
    x = A - center
    k = sf * matern52(A, B, np.exp(theta[2:]))
    k += sl * (x @ (B - center).T)
    return k, sf + sl * np.einsum("ij,ij->i", x, x)


def _extend_kernel(K, row):
    m = len(K)
    out = np.empty((m+1, m+1))
    out[:m, :m] = K
    out[-1] = out[:, -1] = row
    return out


def _condition(basis, Z, n, ybar, sse, theta, center, var, jitter, old=None, K=None):
    m = len(Z)
    noise = np.exp(var.eta) / n + jitter
    if (old is not None and m == len(old.Z)+1 and np.array_equal(old.n, n[:-1])
            and np.array_equal(old.Z, Z[:-1])):
        k, diag = _kernel(Z[-1:], old.Z, theta, center)
        K = _extend_kernel(old.K, np.r_[k[0], diag])
        v = old.inv_l @ k[0]
        inv_l = np.zeros((m, m), order="F")
        inv_l[:-1, :-1] = old.inv_l
        inv_l[-1, -1] = 1 / np.sqrt(diag[0] + noise[-1] - v @ v)
        inv_l[-1, :-1] = -inv_l[-1, -1] * (v @ old.inv_l)
    else:
        if old is not None and np.array_equal(old.Z, Z):
            K = old.K
        if K is None:
            K, _ = _kernel(Z, Z, theta, center)
        inv_l, _ = dtrtri(_factor(K, noise), lower=True, overwrite_c=True)
    h = inv_l.T @ inv_l.sum(axis=1)
    denom = h.sum()
    beta = h @ ybar / denom
    py = inv_l.T @ (inv_l @ (ybar - beta))
    pdiag = np.einsum("ij,ij->j", inv_l, inv_l) - h*h / denom
    logdet = -2 * np.log(inv_l.diagonal()).sum()
    ell = _likelihood(n, sse, var.eta, logdet, denom, (ybar-beta) @ py)
    return JointHetGP(basis, Z, n, ybar, theta, center, var, jitter,
                      inv_l, beta, py, pdiag, h, denom, ell, K)


def recondition(model, U, n, ybar, sse):
    """One new LOO/Fisher coordinate pass with fixed kernel hyperparameters."""
    Z = transform_basis(U, model.basis)
    v = model.variance
    args = (model.basis, Z, n, ybar, sse, model.theta, model.center)
    eta = model._extend_eta(Z)
    init = VarianceGP(v.eta0, 0., v.psi, eta, 0.)
    first = _condition(*args, init, model.jitter, model)
    if v.tau2 == 0:
        return first
    if np.array_equal(model.Z, Z[:-1]):
        K = _extend_kernel(v.K, v.tau2 * matern52(Z[-1:], Z, v.psi)[0])
    elif np.array_equal(model.Z, Z):
        K = v.K
    else:
        K = v.tau2 * matern52(Z, Z, v.psi)
    start = np.pad(v.alpha, (0, len(n) - len(model.n))) if len(n) >= len(model.n) else None
    var = laplace_variance(K, v.eta0, v.psi, first._loo_data(sse), start)
    return _condition(*args, var, model.jitter, K=first.K)
