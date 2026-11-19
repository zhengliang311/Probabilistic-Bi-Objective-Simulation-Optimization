"""Shrunk Gaussian location-scale working posterior for raw Tan constraint G.

The first replicated response block fixes normalization and Gaussian priors.
Conditional on log-scale gamma, the mean coefficients beta are integrated
exactly. A multivariate-t Laplace proposal, mixed with the gamma prior, is
corrected by the exact collapsed posterior density. A subsequent raw G is
conditioned on once, with a Gaussian rank-one beta update for every particle.
"""

from dataclasses import dataclass, replace

import numpy as np
from scipy.linalg import cho_solve, cholesky
from scipy.optimize import minimize
from scipy.special import logsumexp, ndtr, ndtri
from scipy.stats import multivariate_t

from .features import tan_features


Z95 = float(ndtri(.95))
_LOG_2PI = float(np.log(2. * np.pi))


def _coordinates(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if (x.ndim != 2 or x.shape[1] != 5 or len(x) == 0
            or not np.isfinite(x).all() or np.any((x < 0.) | (x > 1.))):
        raise ValueError("finite five-dimensional normalized coordinates in [0, 1] required")
    return x


def _scale_features(x):
    return np.column_stack((np.ones(len(x)), 2. * x - 1.))


def _initial_prior(x, raw_g, initial_count):
    """Use only the replicated initialization for physical normalization/priors."""
    if not isinstance(initial_count, int) or not 2 <= initial_count <= len(x):
        raise ValueError("initial_count must identify a replicated response prefix")
    initial_x, initial_g = x[:initial_count], raw_g[:initial_count]
    center = float(np.mean(initial_g))
    scale = float(np.std(initial_g, ddof=1))
    unique, inverse, counts = np.unique(initial_x, axis=0, return_inverse=True,
                                        return_counts=True)
    if len(unique) == initial_count or not np.isfinite(scale) or scale <= 0.:
        raise ValueError("initialization needs positive spread and replicated designs")
    means = np.bincount(inverse, weights=initial_g) / counts
    pooled = float(np.sqrt(np.sum((initial_g - means[inverse]) ** 2)
                           / (initial_count - len(unique))))
    if pooled <= 0. or not np.isfinite(pooled):
        raise ValueError("initialization needs positive within-design variance")
    gamma_mean = np.r_[np.log(pooled / scale), np.zeros(5)]
    gamma_sd = np.r_[.75, np.full(5, .35)]
    beta_mean = np.zeros(11)
    beta_sd = np.r_[2., np.full(10, .75)]
    return center, scale, beta_mean, beta_sd, gamma_mean, gamma_sd


def _conditional(phi, psi, y, gamma, beta_mean, beta_sd):
    """Exact Gaussian beta posterior and log p(y|gamma), incl. determinant."""
    eta = psi @ gamma
    # Beyond this range the Gaussian likelihood is numerically negligible for
    # the initialization-scale problem; reject such t-proposal draws by -inf.
    if not np.isfinite(eta).all() or np.max(np.abs(eta)) > 30.:
        return None
    inverse_variance = np.exp(-2. * eta)
    precision0 = 1. / beta_sd ** 2
    precision = np.diag(precision0) + phi.T @ (phi * inverse_variance[:, None])
    factor = cholesky(precision, lower=True, check_finite=False)
    rhs = precision0 * beta_mean + phi.T @ (inverse_variance * y)
    mean = cho_solve((factor, True), rhs, check_finite=False)
    covariance = cho_solve((factor, True), np.eye(len(beta_mean)),
                           check_finite=False)
    quadratic = (np.dot(y * inverse_variance, y)
                 + np.dot(beta_mean * precision0, beta_mean) - np.dot(rhs, mean))
    log_marginal = -.5 * (len(y) * _LOG_2PI + 2. * np.sum(eta)
                            + 2. * np.sum(np.log(beta_sd))
                            + 2. * np.sum(np.log(np.diag(factor))) + quadratic)
    residual = y - phi @ mean
    beta_variance = np.einsum("ij,jk,ik->i", phi, covariance, phi)
    gradient = psi.T @ (-1. + inverse_variance * (residual ** 2 + beta_variance))
    return mean, covariance, float(log_marginal), gradient


def _log_gamma_prior(gamma, mean, sd):
    z = (gamma - mean) / sd
    return -.5 * (len(gamma) * _LOG_2PI + 2. * np.sum(np.log(sd))
                   + np.dot(z, z))


def _gamma_target(phi, psi, y, gamma, beta_mean, beta_sd,
                  gamma_mean, gamma_sd):
    conditional = _conditional(phi, psi, y, gamma, beta_mean, beta_sd)
    if conditional is None:
        return -np.inf, None, None
    mean, covariance, log_marginal, likelihood_gradient = conditional
    log_target = log_marginal + _log_gamma_prior(gamma, gamma_mean, gamma_sd)
    gradient = likelihood_gradient - (gamma - gamma_mean) / gamma_sd ** 2
    return log_target, gradient, (mean, covariance)


def _laplace_proposal(phi, psi, y, beta_mean, beta_sd, gamma_mean, gamma_sd):
    def target(gamma):
        value, gradient, _ = _gamma_target(phi, psi, y, gamma, beta_mean,
                                            beta_sd, gamma_mean, gamma_sd)
        if gradient is None:
            return 1e100, np.zeros(len(gamma))
        return -value, -gradient

    # Both starts depend on the current response prefix only. The second start
    # is a deterministic prior-scale perturbation to reduce a single-mode miss.
    starts = (gamma_mean, gamma_mean + gamma_sd * np.r_[.35, np.ones(5) * .25])
    fits = [minimize(target, start, jac=True, method="BFGS",
                     options={"gtol": 1e-5, "maxiter": 250}) for start in starts]
    best = min(fits, key=lambda result: result.fun)
    mode = np.asarray(best.x)
    if not np.isfinite(best.fun) or not np.isfinite(mode).all():
        raise RuntimeError("collapsed scale posterior optimization failed")
    hessian = np.empty((6, 6))
    for j in range(6):
        delta = 1e-4 * max(1., abs(mode[j]))
        shift = np.zeros(6)
        shift[j] = delta
        hessian[:, j] = (target(mode + shift)[1] - target(mode - shift)[1]) / (2. * delta)
    hessian = .5 * (hessian + hessian.T)
    eigenvalues, vectors = np.linalg.eigh(hessian)
    # Curvature regularization changes only the proposal, never the target.
    positive = np.maximum(eigenvalues, max(np.max(eigenvalues), 1.) * 1e-4)
    shape = (vectors * (1.25 / positive)) @ vectors.T
    return mode, shape, {"map_gradient_norm": float(np.linalg.norm(best.jac)),
                         "curvature_min_eigenvalue": float(np.min(eigenvalues)),
                         "map_optimizer_success": bool(best.success)}


@dataclass(frozen=True)
class ShrunkHeteroConstraint:
    gamma_particles: np.ndarray
    weights: np.ndarray
    beta_means: np.ndarray
    beta_covariances: np.ndarray
    response_center: float
    response_scale: float
    data_count: int
    diagnostics: dict

    @property
    def effective_sample_size(self):
        return float(1. / np.sum(self.weights ** 2))

    def joint_paths(self, x, rng, n_paths=None):
        """One sampled (beta,gamma) pair covers the whole candidate pool."""
        x = _coordinates(x)
        if n_paths is None:
            indices = np.arange(len(self.weights))
            path_weights = self.weights.copy()
        else:
            if not isinstance(n_paths, int) or n_paths < 1:
                raise ValueError("n_paths must be positive")
            indices = rng.choice(len(self.weights), size=n_paths, p=self.weights)
            path_weights = np.full(n_paths, 1. / n_paths)
        factors = np.linalg.cholesky(self.beta_covariances[indices])
        beta = self.beta_means[indices] + np.einsum(
            "pij,pj->pi", factors, rng.normal(size=(len(indices), 11)))
        phi, psi = tan_features(x), _scale_features(x)
        mean = self.response_center + self.response_scale * (beta @ phi.T)
        sd = self.response_scale * np.exp(self.gamma_particles[indices] @ psi.T)
        return {"mean": mean, "noise_sd": sd,
                "event_probability": ndtr(mean / sd),
                "quantile_95": mean + Z95 * sd,
                "gamma_index": indices, "weights": path_weights}

    def summarize(self, x, alpha=.05):
        """Integrate beta analytically within each gamma particle."""
        x = _coordinates(x)
        if not 0. < alpha < 1.:
            raise ValueError("alpha must be in (0, 1)")
        phi, psi = tan_features(x), _scale_features(x)
        mean = self.beta_means @ phi.T
        latent_variance = np.einsum("ni,pij,nj->pn", phi,
                                    self.beta_covariances, phi)
        variance = np.exp(2. * self.gamma_particles @ psi.T)
        event = ndtr((self.response_center / self.response_scale + mean)
                     / np.sqrt(variance + latent_variance))
        threshold = ndtri(alpha) * np.sqrt(variance) - self.response_center / self.response_scale
        feasibility = ndtr((threshold - mean) / np.sqrt(latent_variance))
        quantile = (self.response_center + self.response_scale
                    * (mean + Z95 * np.sqrt(variance)))
        return {"posterior_mean_event_probability": self.weights @ event,
                "posterior_feasibility_probability": self.weights @ feasibility,
                "posterior_mean_quantile_95": self.weights @ quantile}

    def sample_next_raw_g(self, x, rng):
        """One physical fantasy from the beta-integrated predictive mixture."""
        x = _coordinates(x)
        if len(x) != 1:
            raise ValueError("one action coordinate required")
        k = int(rng.choice(len(self.weights), p=self.weights))
        h, t = tan_features(x)[0], _scale_features(x)[0]
        variance = (h @ self.beta_covariances[k] @ h
                    + np.exp(2. * t @ self.gamma_particles[k]))
        raw_g = (self.response_center + self.response_scale
                 * (h @ self.beta_means[k] + np.sqrt(variance) * rng.normal()))
        return float(raw_g), k

    def update_with_raw_g(self, x, raw_g):
        """Exactly condition each retained gamma particle on one raw response."""
        x = _coordinates(x)
        if len(x) != 1 or not np.isscalar(raw_g) or not np.isfinite(raw_g):
            raise ValueError("one finite physical raw G and one action coordinate required")
        h, t = tan_features(x)[0], _scale_features(x)[0]
        standardized = (float(raw_g) - self.response_center) / self.response_scale
        sh = self.beta_covariances @ h
        predictive_variance = (np.einsum("pi,i->p", sh, h)
                               + np.exp(2. * self.gamma_particles @ t))
        residual = standardized - self.beta_means @ h
        log_density = -.5 * (_LOG_2PI + np.log(predictive_variance)
                              + residual ** 2 / predictive_variance)
        log_weights = np.log(self.weights) + log_density
        updated_weights = np.exp(log_weights - logsumexp(log_weights))
        updated_means = self.beta_means + (sh / predictive_variance[:, None]) * residual[:, None]
        updated_covariances = (self.beta_covariances
                               - np.einsum("pi,pj,p->pij", sh, sh,
                                           1. / predictive_variance))
        updated_covariances = .5 * (updated_covariances
                                    + updated_covariances.transpose(0, 2, 1))
        updated_diagnostics = dict(self.diagnostics)
        updated_diagnostics["importance_ess"] = float(1. / np.sum(updated_weights ** 2))
        return replace(self, weights=updated_weights, beta_means=updated_means,
                       beta_covariances=updated_covariances,
                       data_count=self.data_count + 1, diagnostics=updated_diagnostics)


def fit_shrunk_hetero_constraint(x, raw_g, *, rng, initial_count=128,
                                  n_particles=256):
    """Fit the collapsed posterior to one raw-G response per physical call.

    Priors and normalization use only the first ``initial_count`` replicated
    responses, while all supplied responses enter the likelihood exactly once.
    The returned importance ESS diagnoses whether the scale approximation is
    usable on the given prefix; this fit makes no calibration claim.
    """
    x = _coordinates(x)
    raw_g = np.asarray(raw_g, dtype=float)
    if raw_g.shape != (len(x),) or not np.isfinite(raw_g).all():
        raise ValueError("one finite raw G response per coordinate required")
    if not isinstance(n_particles, int) or n_particles < 2:
        raise ValueError("at least two scale particles required")
    center, scale, beta_mean, beta_sd, gamma_mean, gamma_sd = _initial_prior(
        x, raw_g, initial_count)
    y = (raw_g - center) / scale
    phi, psi = tan_features(x), _scale_features(x)
    mode, shape, diagnostics = _laplace_proposal(
        phi, psi, y, beta_mean, beta_sd, gamma_mean, gamma_sd)
    proposal = multivariate_t(loc=mode, shape=shape, df=5.)
    from_laplace = rng.random(n_particles) < .9
    gamma = np.empty((n_particles, 6))
    gamma[from_laplace] = proposal.rvs(size=int(np.sum(from_laplace)), random_state=rng)
    gamma[~from_laplace] = rng.normal(gamma_mean, gamma_sd,
                                      size=(int(np.sum(~from_laplace)), 6))
    log_q = logsumexp(np.stack((np.log(.9) + proposal.logpdf(gamma),
                               np.log(.1) + np.array([
                                   _log_gamma_prior(g, gamma_mean, gamma_sd)
                                   for g in gamma]))), axis=0)
    log_weights = np.full(n_particles, -np.inf)
    beta_means = np.empty((n_particles, 11))
    beta_covariances = np.empty((n_particles, 11, 11))
    for k, particle in enumerate(gamma):
        target, _, conditional = _gamma_target(phi, psi, y, particle,
                                                 beta_mean, beta_sd,
                                                 gamma_mean, gamma_sd)
        if conditional is not None:
            log_weights[k] = target - log_q[k]
            beta_means[k], beta_covariances[k] = conditional
    if not np.isfinite(logsumexp(log_weights)):
        raise RuntimeError("scale proposal missed the posterior")
    weights = np.exp(log_weights - logsumexp(log_weights))
    retained = weights > 0.
    gamma = gamma[retained]
    beta_means = beta_means[retained]
    beta_covariances = beta_covariances[retained]
    weights = weights[retained]
    weights /= weights.sum()
    diagnostics.update({"importance_ess": float(1. / np.sum(weights ** 2)),
                        "particle_count": n_particles,
                        "finite_particles": int(np.isfinite(log_weights).sum()),
                        "retained_particles": len(weights),
                        "response_count": len(raw_g),
                        "initial_count": initial_count,
                        "initial_pooled_sd": float(np.exp(gamma_mean[0]) * scale)})
    return ShrunkHeteroConstraint(gamma, weights, beta_means, beta_covariances,
                                  center, scale, len(raw_g), diagnostics)
