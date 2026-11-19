"""Small empirical sparse working models fitted to original observations.

The Gaussian objective is mean negative log likelihood plus weighted exact L1
and ridge penalties. Alternating mean and log-variance subproblems are convex;
their joint problem is not. No covariance estimate or coverage claim is made.
Pass all public domain features as ``bound_features`` to impose variance limits
throughout that domain. Predictions outside the declared range raise, never clip.
"""
from __future__ import annotations

from dataclasses import dataclass
import time
import numpy as np
from scipy.optimize import minimize, nnls, LinearConstraint
from scipy.special import expit, log_expit

CERTIFICATE_LEVEL = "empirical_uncertified"


class NumericalFitError(RuntimeError):
    """Fit failure retaining attempted numerical diagnostics for the runner."""
    def __init__(self, message, diagnostics):
        super().__init__(message)
        self.diagnostics = diagnostics


def _features(value, width=None, *, allow_empty=False):
    value = np.asarray(value, dtype=float)
    if value.ndim != 2 or not np.all(np.isfinite(value)):
        raise ValueError("features must be a finite two-dimensional matrix")
    if value.shape[1] < 1 or (width is not None and value.shape[1] != width):
        raise ValueError("feature width mismatch")
    if len(value) == 0 and not allow_empty:
        raise ValueError("features must be nonempty")
    if len(value) and not np.allclose(value[:, 0], 1.0, rtol=0, atol=1e-12):
        raise ValueError("the first feature must be the constant intercept 1")
    return value


def _response(value, rows, *, binary=False):
    value = np.asarray(value, dtype=float)
    if value.shape != (rows,) or not np.all(np.isfinite(value)):
        raise ValueError("response must be one finite value per row")
    if binary and not np.all((value == 0) | (value == 1)):
        raise ValueError("event response must contain only 0 and 1")
    return value


def _settings(p, regularization, ridge, penalty_weights, coefficient_bound):
    if not np.isfinite(regularization) or regularization < 0:
        raise ValueError("regularization must be finite and nonnegative")
    if not np.isfinite(ridge) or ridge <= 0:
        raise ValueError("ridge must be finite and positive")
    if not np.isfinite(coefficient_bound) or coefficient_bound <= 0:
        raise ValueError("coefficient_bound must be finite and positive")
    weights = np.ones(p) if penalty_weights is None else np.asarray(penalty_weights, float).copy()
    if weights.shape != (p,) or not np.all(np.isfinite(weights)) or np.any(weights < 0):
        raise ValueError("penalty weights must be finite and nonnegative")
    weights[0] = 0.0
    return weights


def _split_matrix(p):
    result = np.zeros((p, 2 * p - 1))
    result[0, 0] = 1
    if p > 1:
        result[1:, 1:p] = np.eye(p - 1)
        result[1:, p:] = -np.eye(p - 1)
    return result


def _split(theta):
    return np.r_[theta[0], np.maximum(theta[1:], 0), np.maximum(-theta[1:], 0)]


def _bounds(p, coefficient_bound, intercept=None):
    low, high = (-coefficient_bound, coefficient_bound) if intercept is None else intercept
    return [(low, high)] + [(0.0, coefficient_bound)] * (2 * p - 2)


def _kkt(z, gradient, bounds, linear=None, lower=None, upper=None):
    """Numerical KKT residual for split convex subproblems, not a proof."""
    normals = []
    violations = []
    active_tolerance = 2e-6
    eye = np.eye(len(z))
    for i, (lo, hi) in enumerate(bounds):
        violations.extend((lo - z[i], z[i] - hi))
        if z[i] - lo <= active_tolerance:
            normals.append(-eye[i])
        if hi - z[i] <= active_tolerance:
            normals.append(eye[i])
    if linear is not None:
        values = linear @ z
        violations.extend(np.maximum(lower - values, values - upper))
        normals.extend(-linear[values - lower <= active_tolerance])
        normals.extend(linear[upper - values <= active_tolerance])
    if normals:
        matrix = np.asarray(normals).T
        try:
            multipliers, _ = nnls(matrix, -gradient, maxiter=max(1000, 10 * matrix.shape[1]))
            residual = gradient + matrix @ multipliers
        except RuntimeError:
            residual = gradient
    else:
        residual = gradient
    return {"stationarity_inf": float(np.max(np.abs(residual))),
            "primal_violation": float(max(0.0, max(violations, default=0.0)))}


def gaussian_objective_gradient(H, y, beta, gamma):
    """Unpenalized mean Gaussian NLL and analytic coefficient gradients."""
    eta = H @ gamma
    residual = H @ beta - y
    inverse = np.exp(-eta)
    value = .5 * np.mean(np.log(2 * np.pi) + eta + residual * residual * inverse)
    return (float(value), H.T @ (residual * inverse) / len(y),
            .5 * H.T @ (1 - residual * residual * inverse) / len(y))


@dataclass
class LocationScaleModel:
    beta: np.ndarray
    gamma: np.ndarray
    variance_bounds: tuple[float, float]
    diagnostics: dict

    def predict(self, H):
        H = _features(H, len(self.beta), allow_empty=True)
        eta = H @ self.gamma
        low, high = np.log(self.variance_bounds)
        if np.any(eta < low - 1e-7) or np.any(eta > high + 1e-7):
            raise ValueError("prediction is outside the declared log-variance range; include its features in bound_features")
        return H @ self.beta, np.exp(eta)

    def logpdf(self, H, y):
        mean, variance = self.predict(H)
        y = _response(y, len(mean))
        return -.5 * (np.log(2 * np.pi * variance) + (y - mean) ** 2 / variance)


@dataclass
class EventModel:
    beta: np.ndarray
    diagnostics: dict

    def predict_proba(self, H):
        H = _features(H, len(self.beta), allow_empty=True)
        return expit(H @ self.beta)

    def logpmf(self, H, b):
        H = _features(H, len(self.beta), allow_empty=True)
        b = _response(b, len(H), binary=True)
        eta = H @ self.beta
        return b * log_expit(eta) + (1 - b) * log_expit(-eta)


def fit_location_scale(H, y, regularization=0.01, variance_bounds=(1e-4, 100.0),
                       max_iter=40, *, bound_features=None, ridge=1e-4,
                       penalty_weights=None, coefficient_bound=100.0,
                       n_starts=2, tolerance=1e-7, kkt_tolerance=2e-3,
                       prior_mean=0.0, prior_variance=1.0,
                       constant_variance=False):
    """Fit one output with independent exact-L1 mean and log-variance supports.

    Two deterministic starts are used by default; all raw rows enter every fit.
    ``regularization`` applies to each head, with an unpenalized intercept and
    positive ridge on all coefficients. SLSQP supplies only local numerical
    convergence for the alternating joint procedure; inspect diagnostics.
    """
    begin = time.perf_counter()
    H = _features(H, allow_empty=True)
    y = _response(y, len(H))
    p = H.shape[1]
    weights = _settings(p, regularization, ridge, penalty_weights, coefficient_bound)
    variance_bounds = tuple(float(v) for v in variance_bounds)
    if len(variance_bounds) != 2 or not (0 < variance_bounds[0] < variance_bounds[1] < np.inf):
        raise ValueError("variance_bounds must be two finite increasing positive values")
    if max_iter < 1 or n_starts not in (1, 2) or tolerance <= 0 or kkt_tolerance <= 0:
        raise ValueError("invalid iteration, start, or tolerance settings")
    domain = H if bound_features is None else _features(bound_features, p)
    if len(H) and bound_features is not None:
        domain = np.unique(np.vstack([H, domain]), axis=0)
    if not len(H):
        if not np.isfinite(prior_mean) or not variance_bounds[0] <= prior_variance <= variance_bounds[1]:
            raise ValueError("prior mean/variance are invalid")
        beta = np.zeros(p); beta[0] = prior_mean
        gamma = np.zeros(p); gamma[0] = np.log(prior_variance)
        return LocationScaleModel(beta, gamma, variance_bounds, {
            "certificate_level": CERTIFICATE_LEVEL, "converged": True,
            "status": "proper_normal_prior_no_observations", "n_rows": 0,
            "n_starts": 0, "wall_seconds": time.perf_counter() - begin})
    transform = _split_matrix(p)
    penalty = regularization * np.r_[0., weights[1:], weights[1:]]
    loglow, loghigh = np.log(variance_bounds)
    linear = domain @ transform
    linear_constraint = LinearConstraint(linear, loglow, loghigh)
    beta_bounds = _bounds(p, coefficient_bound)
    gamma_bounds = _bounds(p, coefficient_bound, (loglow, loghigh))
    if constant_variance:
        gamma_bounds = [(loglow, loghigh)] + [(0., 0.)] * (2 * p - 2)
    records = []
    candidates = []
    total_evaluations = 0
    for start in range(n_starts):
        beta = np.zeros(p)
        beta[0] = np.clip(np.mean(y), -coefficient_bound, coefficient_bound)
        if start == 1:
            beta = np.linalg.solve(H.T @ H / len(H) + ridge * np.eye(p), H.T @ y / len(H))
            beta = np.clip(beta, -coefficient_bound, coefficient_bound)
        gamma = np.zeros(p)
        gamma[0] = np.log(np.clip(np.mean((y - H @ beta) ** 2), *variance_bounds))
        values = []
        subproblem_success = True
        messages = []
        evaluations = 0
        for iteration in range(int(max_iter)):
            fixed_gamma = gamma.copy()
            def beta_fun(z):
                value, gradient, _ = gaussian_objective_gradient(H, y, transform @ z, fixed_gamma)
                theta = transform @ z
                return value + .5 * ridge * (theta @ theta) + penalty @ z, transform.T @ (gradient + ridge * theta) + penalty
            fit_beta = minimize(beta_fun, _split(beta), jac=True, method="L-BFGS-B", bounds=beta_bounds,
                                options={"ftol": 1e-12, "gtol": 1e-8, "maxiter": 500, "maxls": 40})
            beta = transform @ fit_beta.x
            fixed_beta = beta.copy()
            def gamma_fun(z):
                theta = transform @ z
                # SLSQP may evaluate an infeasible trial. Keep exp finite while
                # preserving the actual objective throughout the feasible domain.
                eta = H @ theta
                if np.any(np.abs(eta) > 600):
                    return 1e200 + float(np.sum(eta * eta)), 2 * transform.T @ H.T @ eta
                value, _, gradient = gaussian_objective_gradient(H, y, fixed_beta, theta)
                return value + .5 * ridge * (theta @ theta) + penalty @ z, transform.T @ (gradient + ridge * theta) + penalty
            fit_gamma = minimize(gamma_fun, _split(gamma), jac=True, method="SLSQP", bounds=gamma_bounds,
                                 constraints=[linear_constraint], options={"ftol": 1e-10, "maxiter": 250})
            gamma = transform @ fit_gamma.x
            evaluations += int(fit_beta.nfev + fit_gamma.nfev)
            subproblem_success &= bool(fit_beta.success and fit_gamma.success)
            if not fit_beta.success: messages.append("mean: " + str(fit_beta.message))
            if not fit_gamma.success: messages.append("log_variance: " + str(fit_gamma.message))
            nll, _, _ = gaussian_objective_gradient(H, y, beta, gamma)
            value = nll + regularization * (weights @ np.abs(beta) + weights @ np.abs(gamma)) + .5 * ridge * (beta @ beta + gamma @ gamma)
            values.append(float(value))
            if len(values) > 1 and abs(values[-2] - value) <= tolerance * max(1., abs(value)):
                break
        _, gb, gg = gaussian_objective_gradient(H, y, beta, gamma)
        beta_kkt = _kkt(_split(beta), transform.T @ (gb + ridge * beta) + penalty, beta_bounds)
        gamma_kkt = _kkt(_split(gamma), transform.T @ (gg + ridge * gamma) + penalty, gamma_bounds, linear, loglow, loghigh)
        stationarity = max(beta_kkt["stationarity_inf"], gamma_kkt["stationarity_inf"])
        violation = max(beta_kkt["primal_violation"], gamma_kkt["primal_violation"])
        descending = bool(np.all(np.diff(values) <= 1e-6 * np.maximum(1., np.abs(values[:-1]))))
        converged = bool(subproblem_success and stationarity <= kkt_tolerance and violation <= 1e-7 and descending)
        record = {"start": start, "objective": values[-1], "objective_history": values,
                  "alternating_iterations": len(values), "function_evaluations": evaluations,
                  "subproblem_success": subproblem_success, "messages": messages,
                  "beta_kkt": beta_kkt, "gamma_kkt": gamma_kkt,
                  "monotone_objective": descending, "converged": converged}
        records.append(record)
        candidates.append((beta.copy(), gamma.copy()))
        total_evaluations += evaluations
    feasible = [i for i, r in enumerate(records) if max(r["beta_kkt"]["primal_violation"], r["gamma_kkt"]["primal_violation"]) <= 1e-7 and np.isfinite(r["objective"])]
    if not feasible:
        raise NumericalFitError("all location-scale starts failed domain feasibility", {
            "certificate_level": CERTIFICATE_LEVEL, "converged": False,
            "n_rows": len(H), "n_starts": n_starts, "starts": records,
            "total_function_evaluations": total_evaluations,
            "wall_seconds": time.perf_counter() - begin})
    best = min(feasible, key=lambda i: records[i]["objective"])
    beta, gamma = candidates[best]
    diagnostics = {"certificate_level": CERTIFICATE_LEVEL, "converged": records[best]["converged"],
                   "status": "local_numerical_solution" if records[best]["converged"] else "numerical_convergence_not_established",
                   "n_rows": len(H), "bound_rows": len(domain), "n_features": p,
                   "n_starts": n_starts, "selected_start": best, "starts": records,
                   "total_function_evaluations": total_evaluations,
                   "active_mean_columns": np.flatnonzero(np.abs(beta) > 1e-7).tolist(),
                   "active_log_variance_columns": np.flatnonzero(np.abs(gamma) > 1e-7).tolist(),
                   "variance_bound_hits": int(np.sum((domain @ gamma <= loglow + 1e-6) | (domain @ gamma >= loghigh - 1e-6))),
                   "regularization": regularization, "ridge": ridge,
                   "variance_structure": "constant" if constant_variance else "same_public_dictionary",
                   "global_optimality_claim": False, "all_raw_rows_used": True,
                   "wall_seconds": time.perf_counter() - begin}
    return LocationScaleModel(beta, gamma, variance_bounds, diagnostics)


def fit_homoscedastic(H, y, regularization=0.05, variance_bounds=(1e-4, 100.),
                      *, bound_features=None, **kwargs):
    """Strong baseline: identical sparse mean library, one shared variance.

    The same raw Gaussian objective and costed alternating/multistart procedure
    are used, with every nonconstant gamma coefficient constrained to zero.
    This is not an intercept-only response-mean baseline.
    """
    if "constant_variance" in kwargs:
        raise ValueError("fit_homoscedastic fixes constant_variance=True")
    return fit_location_scale(H, y, regularization=regularization,
        variance_bounds=variance_bounds, bound_features=bound_features,
        constant_variance=True, **kwargs)


def fit_event(H, b, regularization=0.01, *, ridge=1e-4, penalty_weights=None,
              coefficient_bound=100.0, max_iter=500, prior_alpha=1.0, prior_beta=1.0):
    """Exact-L1 logistic event model, with a proper Beta prior at zero rows.

    At positive sample size a ridge-regularized conditional Bernoulli likelihood
    is used. The zero-row Beta prior is a predictive initialization, not a claim
    that the fitted logistic model is a conjugate Beta posterior.
    """
    begin = time.perf_counter()
    H = _features(H, allow_empty=True)
    b = _response(b, len(H), binary=True)
    p = H.shape[1]
    weights = _settings(p, regularization, ridge, penalty_weights, coefficient_bound)
    if not (np.isfinite(prior_alpha) and np.isfinite(prior_beta) and prior_alpha > 0 and prior_beta > 0):
        raise ValueError("Beta prior parameters must be positive and finite")
    beta = np.zeros(p)
    beta[0] = np.log(prior_alpha / prior_beta)
    if not len(H):
        return EventModel(beta, {"certificate_level": CERTIFICATE_LEVEL, "converged": True,
            "status": "proper_beta_prior_predictive_no_observations", "n_rows": 0,
            "wall_seconds": time.perf_counter() - begin})
    beta[0] = np.log((np.sum(b) + .5) / (len(b) - np.sum(b) + .5))
    transform = _split_matrix(p)
    penalty = regularization * np.r_[0., weights[1:], weights[1:]]
    bounds = _bounds(p, coefficient_bound)
    def fun(z):
        theta = transform @ z
        eta = H @ theta
        value = np.mean(np.logaddexp(0., eta) - b * eta) + .5 * ridge * (theta @ theta) + penalty @ z
        gradient = H.T @ (expit(eta) - b) / len(b) + ridge * theta
        return float(value), transform.T @ gradient + penalty
    result = minimize(fun, _split(beta), jac=True, method="L-BFGS-B", bounds=bounds,
                      options={"maxiter": int(max_iter), "ftol": 1e-12, "gtol": 1e-8, "maxls": 40})
    beta = transform @ result.x
    residual = _kkt(_split(beta), fun(_split(beta))[1], bounds)
    return EventModel(beta, {"certificate_level": CERTIFICATE_LEVEL,
        "converged": bool(result.success and residual["stationarity_inf"] <= 1e-4),
        "status": str(result.message), "n_rows": len(H), "n_features": p,
        "kkt": residual, "objective": float(fun(_split(beta))[0]),
        "function_evaluations": int(result.nfev), "iterations": int(result.nit),
        "active_columns": np.flatnonzero(np.abs(beta) > 1e-7).tolist(),
        "uses_only_event_observations": True, "wall_seconds": time.perf_counter() - begin})
