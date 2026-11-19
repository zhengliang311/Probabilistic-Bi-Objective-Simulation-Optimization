"""Finite-feature Bayesian ALD working model for raw chance-constraint G.

This experimental model conditions on fixed Gaussian coefficient priors and a
fixed response normalization. Elliptical-slice particles approximate its
posterior; importance reweighting approximates one further raw-G update. It
does not provide distribution-free conditional feasibility guarantees.
"""

from dataclasses import dataclass, replace

import numpy as np
from scipy.special import logsumexp

from .features import tan_features


TAU = 0.95
_TAIL = 0.05
_BETA_MEAN = np.zeros(11)
_BETA_SD = np.r_[2., np.full(10, .75)]
_ETA_MEAN = np.r_[np.log(.05), np.zeros(5)]
_ETA_SD = np.r_[.75, np.full(5, .5)]


def initial_g_normalization(g_initial):
    """Fix center and scale from exactly the first 128 physical G responses."""
    g_initial = np.asarray(g_initial, dtype=float)
    if g_initial.shape != (128,) or not np.isfinite(g_initial).all():
        raise ValueError("exactly 128 finite initialization G responses are required")
    center = float(np.mean(g_initial))
    scale = float(np.std(g_initial, ddof=1))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("initialization G must have positive sample standard deviation")
    return center, scale


def _coordinates(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.ndim != 2 or x.shape[1] != 5 or not len(x) or not np.isfinite(x).all():
        raise ValueError("nonempty finite five-dimensional normalized coordinates required")
    if np.any((x < 0) | (x > 1)):
        raise ValueError("normalized coordinates must lie in [0, 1]")
    return x


def _scale_features(x):
    return np.column_stack((np.ones(len(x)), 2. * x - 1.))


def ald_logpdf(g, q, b):
    """Physical ALD density with q the conditional 95th quantile."""
    g, q, b = np.broadcast_arrays(np.asarray(g, dtype=float),
                                  np.asarray(q, dtype=float),
                                  np.asarray(b, dtype=float))
    if not (np.isfinite(g).all() and np.isfinite(q).all()
            and np.isfinite(b).all()) or np.any(b <= 0):
        raise ValueError("finite G, q and positive ALD scale are required")
    residual = g - q
    pinball = TAU * np.maximum(residual, 0.) + _TAIL * np.maximum(-residual, 0.)
    return np.log(TAU * _TAIL) - np.log(b) - pinball / b


def ald_cdf(g, q, b):
    """Physical ALD CDF, including its asymmetric left/right branches."""
    g, q, b = np.broadcast_arrays(np.asarray(g, dtype=float),
                                  np.asarray(q, dtype=float),
                                  np.asarray(b, dtype=float))
    if not (np.isfinite(g).all() and np.isfinite(q).all()
            and np.isfinite(b).all()) or np.any(b <= 0):
        raise ValueError("finite G, q and positive ALD scale are required")
    standardized = (g - q) / b
    left = TAU * np.exp(_TAIL * np.minimum(standardized, 0.))
    right = 1. - _TAIL * np.exp(-TAU * np.maximum(standardized, 0.))
    return np.where(standardized < 0, left, right)


def ald_survival(g, q, b):
    """Stable next-response probability of G exceeding a physical threshold."""
    g, q, b = np.broadcast_arrays(np.asarray(g, dtype=float),
                                  np.asarray(q, dtype=float),
                                  np.asarray(b, dtype=float))
    if not (np.isfinite(g).all() and np.isfinite(q).all()
            and np.isfinite(b).all()) or np.any(b <= 0):
        raise ValueError("finite G, q and positive ALD scale are required")
    standardized = (g - q) / b
    left = 1. - TAU * np.exp(_TAIL * np.minimum(standardized, 0.))
    right = _TAIL * np.exp(-TAU * np.maximum(standardized, 0.))
    return np.where(standardized < 0, left, right)


def ald_sample(rng, q, b):
    """Draw physical raw G from the ALD inverse CDF."""
    q, b = np.broadcast_arrays(np.asarray(q, dtype=float), np.asarray(b, dtype=float))
    if not (np.isfinite(q).all() and np.isfinite(b).all()) or np.any(b <= 0):
        raise ValueError("finite q and positive ALD scale are required")
    u = np.clip(rng.random(q.shape), np.finfo(float).tiny, np.nextafter(1., 0.))
    left = q + b / _TAIL * np.log(u / TAU)
    right = q - b / TAU * np.log((1. - u) / _TAIL)
    return np.where(u < TAU, left, right)


def _training_log_likelihood(phi, psi, g, center, scale, beta, eta):
    """Each physical raw G row contributes exactly one ALD likelihood term."""
    q = center + scale * (phi @ beta)
    log_b = np.log(scale) + psi @ eta
    residual = g - q
    pinball = TAU * np.maximum(residual, 0.) + _TAIL * np.maximum(-residual, 0.)
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        terms = np.log(TAU * _TAIL) - log_b - pinball * np.exp(-log_b)
    return float(np.sum(terms)) if np.isfinite(terms).all() else -np.inf


def _elliptical_slice(current, current_loglike, loglike, rng):
    """One exact prior-preserving slice step for a standard-normal block."""
    auxiliary = rng.normal(size=current.shape)
    log_threshold = current_loglike + np.log(rng.random())
    angle = rng.uniform(0., 2. * np.pi)
    lower, upper = angle - 2. * np.pi, angle
    while True:
        candidate = current * np.cos(angle) + auxiliary * np.sin(angle)
        candidate_loglike = loglike(candidate)
        if candidate_loglike >= log_threshold:
            return candidate, candidate_loglike
        if angle < 0.:
            lower = angle
        else:
            upper = angle
        angle = rng.uniform(lower, upper)


@dataclass(frozen=True)
class BayesianALDConstraint:
    """Joint coefficient particles and weights for model-conditional inference."""

    beta_particles: np.ndarray
    eta_particles: np.ndarray
    weights: np.ndarray
    response_center: float
    response_scale: float
    data_count: int

    def joint_paths(self, x):
        """Use one (beta, eta) particle across every candidate design."""
        x = _coordinates(x)
        phi, psi = tan_features(x), _scale_features(x)
        q = self.response_center + self.response_scale * (self.beta_particles @ phi.T)
        b = self.response_scale * np.exp(self.eta_particles @ psi.T)
        event = ald_survival(0., q, b)
        return {"quantile_95": q, "ald_scale": b, "event_probability": event}

    def summarize(self, x):
        """Posterior mean event risk and Pr(physical chance feasibility)."""
        paths = self.joint_paths(x)
        weights = self.weights[:, None]
        return {
            "posterior_feasibility_probability": np.sum(
                weights * (paths["quantile_95"] <= 0.), axis=0),
            "posterior_mean_event_probability": np.sum(
                weights * paths["event_probability"], axis=0),
            "posterior_mean_quantile_95": np.sum(
                weights * paths["quantile_95"], axis=0),
        }

    @property
    def effective_sample_size(self):
        """Importance-weight ESS only; ignores MCMC autocorrelation."""
        return float(1. / np.sum(self.weights ** 2))

    def sample_next_raw_g(self, x, rng):
        """Draw a single action-conditional fantasy G from the particle mixture."""
        paths = self.joint_paths(x)
        if paths["quantile_95"].shape[1] != 1:
            raise ValueError("a fantasy response requires one action design")
        particle = int(rng.choice(len(self.weights), p=self.weights))
        raw_g = float(ald_sample(rng, paths["quantile_95"][particle, 0],
                                 paths["ald_scale"][particle, 0]))
        return raw_g, particle

    def reweight_after_raw_g(self, x, raw_g):
        """Condition on one observed or fantasy physical G, without B again."""
        raw_g = np.asarray(raw_g, dtype=float)
        if raw_g.ndim != 0 or not np.isfinite(raw_g):
            raise ValueError("one finite physical raw G response is required")
        paths = self.joint_paths(x)
        if paths["quantile_95"].shape[1] != 1:
            raise ValueError("one action design is required for the raw-G update")
        increment = ald_logpdf(raw_g, paths["quantile_95"][:, 0],
                               paths["ald_scale"][:, 0])
        log_weights = np.log(self.weights) + increment
        log_total = logsumexp(log_weights)
        if not np.isfinite(log_total):
            raise FloatingPointError("the response has zero density under all particles")
        return replace(self, weights=np.exp(log_weights - log_total),
                       data_count=self.data_count + 1)


def fit_bayesian_ald_constraint(x, raw_g, *, response_center, response_scale,
                                rng, n_particles=128, burn=128, thin=2):
    """Two-block elliptical-slice approximation conditional on fixed priors.

    ``x`` and ``raw_g`` contain one row per physical response, including each
    independent replication at a visited design. The caller supplies the
    initialization-fixed normalization, which this function never recomputes.
    """
    x = _coordinates(x)
    raw_g = np.asarray(raw_g, dtype=float)
    if raw_g.shape != (len(x),) or not np.isfinite(raw_g).all():
        raise ValueError("one finite physical raw G per coordinate row is required")
    if (not np.isfinite([response_center, response_scale]).all()
            or response_scale <= 0):
        raise ValueError("fixed finite center and positive scale are required")
    if (not isinstance(n_particles, int) or n_particles < 1
            or not isinstance(burn, int) or burn < 0
            or not isinstance(thin, int) or thin < 1):
        raise ValueError("positive particle count and thinning, nonnegative burn required")

    phi, psi = tan_features(x), _scale_features(x)
    beta_z, eta_z = np.zeros(11), np.zeros(6)

    def likelihood(bz, ez):
        return _training_log_likelihood(
            phi, psi, raw_g, response_center, response_scale,
            _BETA_MEAN + _BETA_SD * bz, _ETA_MEAN + _ETA_SD * ez)

    current_loglike = likelihood(beta_z, eta_z)
    if not np.isfinite(current_loglike):
        raise FloatingPointError("initial ALD likelihood is nonfinite under fixed normalization")
    betas = np.empty((n_particles, 11))
    etas = np.empty((n_particles, 6))
    total_sweeps = burn + thin * n_particles
    saved = 0
    for sweep in range(total_sweeps):
        beta_z, current_loglike = _elliptical_slice(
            beta_z, current_loglike, lambda z: likelihood(z, eta_z), rng)
        eta_z, current_loglike = _elliptical_slice(
            eta_z, current_loglike, lambda z: likelihood(beta_z, z), rng)
        if sweep >= burn and (sweep - burn + 1) % thin == 0:
            betas[saved] = _BETA_MEAN + _BETA_SD * beta_z
            etas[saved] = _ETA_MEAN + _ETA_SD * eta_z
            saved += 1
    return BayesianALDConstraint(
        beta_particles=betas, eta_particles=etas,
        weights=np.full(n_particles, 1. / n_particles),
        response_center=float(response_center), response_scale=float(response_scale),
        data_count=len(raw_g))
