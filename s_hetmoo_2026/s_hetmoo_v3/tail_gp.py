"""Probit discrepancy GP with leave-one-draw-out Gaussian convolution."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.special import erfcx, log_ndtr, ndtri, softmax

from .joint_hetgp import matern52, transform_basis


def probit_likelihood(delta, site, offset, slope):
    """Log likelihood, gradient and negative diagonal Hessian at the sites.

    Each signed, attenuated draw has its own offset, including at replicated
    sites. The inverse Mills ratio uses erfcx to avoid left-tail underflow.
    """
    arg = offset + slope * delta[site]
    mills = np.sqrt(2 / np.pi) / erfcx(-arg / np.sqrt(2))
    curvature = mills * (arg + mills)
    g = np.bincount(site, slope * mills, minlength=len(delta))
    w = np.bincount(site, slope**2 * curvature, minlength=len(delta))
    return log_ndtr(arg).sum(), g, w


@dataclass
class _Posterior:
    alpha: np.ndarray
    root_w: np.ndarray
    L: np.ndarray
    log_ml: float
    grad_norm: float

    def predict(self, cross, prior_var):
        v = solve_triangular(self.L, (cross * self.root_w).T, lower=True,
                             overwrite_b=True, check_finite=False)
        var = prior_var - np.einsum("ij,ij->j", v, v)
        return cross @ self.alpha, np.maximum(var, 0)


def _laplace(K, site, offset, slope, previous):
    """Damped Newton in GP dual coordinates with B = I + sqrt(W) K sqrt(W)."""
    a = np.zeros(len(K))
    if previous is not None:
        a[:len(previous.alpha)] = previous.alpha
    delta = K @ a
    ll, g, w = probit_likelihood(delta, site, offset, slope)
    obj = ll - 0.5 * (delta @ a)
    for _ in range(30):
        root = np.sqrt(w)
        B = K * root
        B *= root[:, None]
        B.flat[::len(K) + 1] += 1
        L = cholesky(B.T, lower=True, overwrite_a=True, check_finite=False)
        norm = np.linalg.norm(g - a)
        if norm < 1e-9:
            return _Posterior(a, root, L, obj - np.log(L.diagonal()).sum(), norm)
        b = g + w * delta
        target = b - root * cho_solve((L, True), root * (K @ b), check_finite=False)
        step = 1.0
        while step > np.finfo(float).eps:
            trial = a + step * (target - a)
            d = K @ trial
            ll, grad, weight = probit_likelihood(d, site, offset, slope)
            value = ll - 0.5 * (d @ trial)
            if value >= obj - 8 * np.spacing(abs(obj)):
                a, delta, obj, g, w = trial, d, value, grad, weight
                break
            step *= 0.5
    raise ArithmeticError(f"Probit Newton solve failed to converge (norm {norm:g})")


@dataclass
class TailGP:
    """Laplace mixture over unit-probit variance pairs (0,0), (1,0), (1,1)."""

    Z: np.ndarray
    phi: np.ndarray
    basis: str
    K: np.ndarray
    constant: _Posterior
    spatial: _Posterior
    weights: np.ndarray
    mu_delta0: float

    @property
    def grad_norm(self):
        return max(self.constant.grad_norm, self.spatial.grad_norm)

    @property
    def tau_delta(self):
        """Posterior root mean square spatial amplitude."""
        return np.sqrt(self.weights[2])

    def _mix(self, cross):
        m0, v0 = self.constant.predict(np.ones((1, 1)), 1)
        m1, v1 = self.spatial.predict(cross, 2)
        p_null, p0, p1 = self.weights
        mean = p0 * m0 + p1 * m1
        var = (p_null * mean**2 + p0 * (v0 + (m0 - mean)**2)
               + p1 * (v1 + (m1 - mean)**2))
        return self.mu_delta0 + mean, var

    def train_predict(self):
        return self._mix(self.K)

    def predict(self, U):
        Z = transform_basis(np.atleast_2d(U), self.basis)
        return self._mix(1 + matern52(Z, self.Z, self.phi))


def _tail_kernel(Z, phi, previous):
    """Reuse the fixed covariance block between hyperparameter refits."""
    if previous is None or not np.array_equal(phi, previous.phi):
        return 1 + matern52(Z, Z, phi)
    m = len(previous.Z)
    if not np.array_equal(previous.Z, Z[:m]):
        return 1 + matern52(Z, Z, phi)
    if len(Z) == m:
        return previous.K
    K = np.empty((len(Z), len(Z)))
    K[:m, :m] = previous.K
    K[m:] = 1 + matern52(Z[m:], Z, phi)
    K[:m, m:] = K[m:, :m].T
    return K


def fit_tail_gp(model, raw_y3, tau_e, alpha=0.05, tail_mode="pure_binomial", previous=None):
    """Fit the null, global and global-plus-spatial hypotheses on every draw.

    The null and the composite alternative have equal prior odds. Conditional
    on the alternative, the two nonzero covariance choices are equiprobable.
    """
    y = np.concatenate(raw_y3)
    mu, v, noise = model.train_posteriors_and_lodo(y)
    sd = np.sqrt(v + noise)
    shift = 0.0
    if tail_mode == "residual_score":
        # One-sided quantile excess after one Gaussian Bahadur standard error.
        z = ndtri(1 - alpha)
        se = np.sqrt(2 * np.pi * alpha * (1 - alpha) / len(y)) * np.exp(z**2 / 2)
        excess = np.quantile((y - mu) / sd, 1 - alpha) - z
        shift = max(0.0, excess - se)
    elif tail_mode != "pure_binomial":
        raise ValueError(f"Unknown tail mode {tail_mode!r}")

    site = np.repeat(np.arange(len(model.Z)), np.asarray(model.n, dtype=int))
    signed = np.where(y > tau_e, 1.0, -1.0) / sd
    slope = signed * np.sqrt(noise)
    offset = signed * (mu - tau_e) + slope * shift
    null_ml = log_ndtr(offset).sum()
    # The constant covariance has rank one, so its exact latent dimension is one.
    constant = _laplace(np.ones((1, 1)), np.zeros_like(site), offset, slope,
                        previous.constant if previous else None)
    phi = model.phi / 1.5
    K = _tail_kernel(model.Z, phi, previous)
    spatial = _laplace(K, site, offset, slope, previous.spatial if previous else None)
    alternatives = np.array([constant.log_ml, spatial.log_ml])
    weights = softmax(np.r_[null_ml, alternatives - np.log(len(alternatives))])
    return TailGP(model.Z, phi, model.basis, K, constant, spatial, weights, shift)
