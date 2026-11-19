"""Binomial-probit risk GP with a Laplace, hyperparameter plug-in posterior.

Inputs are public normalized designs and event counts. The likelihood never
uses the magnitude of the raw constraint response. The optional Matern term
models a latent risk function, not independent Bernoulli observation noise.
"""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.special import gammaln, log_ndtr, ndtr

from .features import matern52, tan_features


def _binomial_probit_terms(latent, counts, violations):
    """Log likelihood (without combinatorial constants), gradient, -Hessian."""
    f = np.asarray(latent, dtype=float)
    n = np.asarray(counts, dtype=float)
    s = np.asarray(violations, dtype=float)
    log_phi = -.5*f*f - .5*np.log(2*np.pi)
    log_p, log_q = log_ndtr(f), log_ndtr(-f)
    ratio_p, ratio_q = np.exp(log_phi-log_p), np.exp(log_phi-log_q)
    log_likelihood = float(np.sum(s*log_p + (n-s)*log_q))
    gradient = s*ratio_p - (n-s)*ratio_q
    curvature = s*ratio_p*(ratio_p+f) + (n-s)*ratio_q*(ratio_q-f)
    return log_likelihood, gradient, np.maximum(curvature, 0.)


def _laplace_root(root, counts, violations):
    """Laplace posterior for f = root @ w, w ~ N(0, I).

    Feature-only inference has just p coefficients, even when the number of
    observed designs is large. Its evidence determinant and predictive
    covariance use the positive coefficient precision without subtracting
    two large prior covariances.
    """
    weights = np.zeros(root.shape[1])
    f = np.zeros(len(counts))
    objective = _binomial_probit_terms(f, counts, violations)[0]
    for iteration in range(1, 81):
        _, gradient, curvature = _binomial_probit_terms(f, counts, violations)
        gradient_weights = root.T @ gradient-weights
        precision = np.eye(root.shape[1]) + root.T @ (curvature[:, None]*root)
        direction_weights = cho_solve(cho_factor(precision, lower=True), gradient_weights)
        step = 1.
        for _ in range(30):
            next_weights = weights+step*direction_weights
            next_f = root @ next_weights
            next_objective = (_binomial_probit_terms(next_f, counts, violations)[0]
                              - .5*np.dot(next_weights, next_weights))
            if next_objective >= objective - 1e-11:
                break
            step *= .5
        else:
            raise RuntimeError("Binomial-probit Newton line search did not converge")
        change = np.max(np.abs(next_f-f))
        weights, f, objective = next_weights, next_f, next_objective
        next_gradient = _binomial_probit_terms(f, counts, violations)[1]
        stationarity = np.max(np.abs(root.T @ next_gradient-weights))
        if change <= 1e-8 and stationarity <= 1e-8:
            break
    else:
        raise RuntimeError("Binomial-probit Laplace mode did not converge")
    log_likelihood, _, curvature = _binomial_probit_terms(f, counts, violations)
    factor = cho_factor(np.eye(root.shape[1]) + root.T @ (curvature[:, None]*root), lower=True)
    binomial_constant = np.sum(gammaln(counts+1)-gammaln(violations+1)-gammaln(counts-violations+1))
    log_evidence = (log_likelihood + binomial_constant - .5*np.dot(weights, weights)
                    - np.sum(np.log(np.diag(factor[0]))))
    return weights, f, np.sqrt(curvature), factor, float(log_evidence), iteration


def _laplace(kernel, counts, violations):
    """Newton in whitened prior coordinates for a general residual kernel."""
    eigenvalues, eigenvectors = np.linalg.eigh(kernel)
    tolerance = np.finfo(float).eps*len(counts)*np.max(eigenvalues)
    keep = eigenvalues > tolerance
    scales = np.sqrt(eigenvalues[keep])
    basis = eigenvectors[:, keep]
    root = basis*scales[None, :]
    weights, f, sqrt_w, _, log_evidence, iteration = _laplace_root(root, counts, violations)
    factor = cho_factor(np.eye(len(f)) + sqrt_w[:, None]*kernel*sqrt_w[None, :], lower=True)
    a = basis @ (weights/scales)
    return a, f, sqrt_w, factor, float(log_evidence), iteration


@dataclass
class RiskModel:
    x_train: np.ndarray
    feature_scale: float
    residual_lengthscale: float | None
    a: np.ndarray
    feature_coefficients: np.ndarray
    sqrt_w: np.ndarray
    factor: tuple
    diagnostics: dict

    def _kernel(self, x, z):
        covariance = self.feature_scale*(tan_features(x) @ tan_features(z).T)
        if self.residual_lengthscale is not None:
            covariance += matern52(x, z, self.residual_lengthscale)
        return covariance

    def predict(self, x_new, *, covariance=False):
        """Integrate Phi(h) over the Gaussian latent predictive distribution."""
        x = _designs(x_new, self.x_train.shape[1])
        features = tan_features(x)
        mean = features @ self.feature_coefficients
        if self.residual_lengthscale is None:
            root = np.sqrt(self.feature_scale)*features
            solved = cho_solve(self.factor, root.T)
            variance = np.maximum(np.sum(root*solved.T, axis=1), 0.)
            result = {"probability": ndtr(mean/np.sqrt(1.+variance)),
                      "latent_mean": mean, "latent_variance": variance}
            if covariance:
                cov = root @ solved
                result["covariance"] = .5*(cov+cov.T)
            return result
        cross = self._kernel(x, self.x_train)
        mean += matern52(x, self.x_train, self.residual_lengthscale) @ self.a
        weighted_cross = cross*self.sqrt_w[None, :]
        solved = cho_solve(self.factor, weighted_cross.T)
        prior_diagonal = self.feature_scale*np.sum(features*features, axis=1)
        if self.residual_lengthscale is not None:
            prior_diagonal += 1.
        variance = np.maximum(prior_diagonal - np.sum(weighted_cross*solved.T, axis=1), 0.)
        result = {"probability": ndtr(mean/np.sqrt(1.+variance)),
                  "latent_mean": mean, "latent_variance": variance}
        if covariance:
            cov = self._kernel(x, x) - weighted_cross @ solved
            cov = .5*(cov+cov.T)
            np.fill_diagonal(cov, variance)
            result["covariance"] = cov
        return result


def _designs(x, dimension=None):
    value = np.atleast_2d(np.asarray(x, dtype=float))
    if (value.ndim != 2 or not value.shape[0] or not value.shape[1]
            or not np.all(np.isfinite(value)) or np.any(value < 0) or np.any(value > 1)
            or (dimension is not None and value.shape[1] != dimension)):
        raise ValueError("designs must be a nonempty normalized coordinate matrix")
    return value


def fit_risk(x, counts, violations, residual: bool, *, fixed_feature_amplitude=None):
    """Fit risk from counts only; select kernel parameters on training evidence.

    The feature coefficient prior is N(0, amplitude/p I), with amplitude
    selected from (1, 10, 100, 1000, 10000, 100000), with p Tan features.
    The optional residual has unit amplitude and lengthscale in (.2, .5, 1.).
    Selection uses Laplace approximate marginal likelihood on these inputs;
    prediction conditions on the selected hyperparameters, not their posterior.
    Repeated rows remain likelihood factors and are equivalent to summed counts.
    For feature-only sequential updates, fixed_feature_amplitude conditions on
    all current observations at the supplied amplitude without grid selection.
    """
    x = _designs(x)
    counts = np.asarray(counts, dtype=float)
    violations = np.asarray(violations, dtype=float)
    if (counts.shape != (len(x),) or violations.shape != counts.shape
            or not np.all(np.isfinite(counts)) or not np.all(np.isfinite(violations))
            or np.any(counts < 0) or np.any(counts != np.floor(counts))
            or np.any(violations < 0) or np.any(violations > counts)
            or np.any(violations != np.floor(violations))):
        raise ValueError("counts and violations must be integer counts with 0 <= violations <= counts")
    features = tan_features(x)
    feature_gram = (features @ features.T)/features.shape[1] if residual else None
    amplitudes = (1., 10., 100., 1000., 10000., 100000.)
    if fixed_feature_amplitude is not None:
        if residual or not np.isfinite(fixed_feature_amplitude) or fixed_feature_amplitude <= 0:
            raise ValueError("a fixed positive feature amplitude requires residual=False")
        amplitudes = (float(fixed_feature_amplitude),)
    lengthscales = (.2, .5, 1.) if residual else (None,)
    tried, fitted = [], []
    for amplitude in amplitudes:
        for lengthscale in lengthscales:
            if residual:
                kernel = amplitude*feature_gram
                kernel += matern52(x, x, lengthscale)
                a, mode, sqrt_w, factor, evidence, iterations = _laplace(kernel, counts, violations)
                coefficients = (amplitude/features.shape[1])*(features.T @ a)
            else:
                root = np.sqrt(amplitude/features.shape[1])*features
                weights, mode, sqrt_w, factor, evidence, iterations = _laplace_root(root, counts, violations)
                a = _binomial_probit_terms(mode, counts, violations)[1]
                coefficients = np.sqrt(amplitude/features.shape[1])*weights
            tried.append({"feature_amplitude": amplitude, "lengthscale": lengthscale,
                          "log_laplace_evidence": evidence, "newton_iterations": iterations})
            fitted.append((a, mode, sqrt_w, factor, coefficients))
    chosen = max(range(len(tried)), key=lambda i: tried[i]["log_laplace_evidence"])
    a, mode, sqrt_w, factor, feature_coefficients = fitted[chosen]
    amplitude = tried[chosen]["feature_amplitude"]
    lengthscale = tried[chosen]["lengthscale"]
    feature_scale = amplitude/features.shape[1]
    mode_gradient = _binomial_probit_terms(mode, counts, violations)[1]
    if residual:
        chosen_kernel = amplitude*feature_gram
        chosen_kernel += matern52(x, x, lengthscale)
        weighted_train = chosen_kernel*sqrt_w[None, :]
        training_variance = np.maximum(np.diag(chosen_kernel)
                                  - np.sum(weighted_train*cho_solve(factor, weighted_train.T).T, axis=1), 0.)
        mode_equation_error = np.max(np.abs(mode-chosen_kernel @ mode_gradient))
    else:
        root = np.sqrt(feature_scale)*features
        training_variance = np.sum(root*cho_solve(factor, root.T).T, axis=1)
        mode_equation_error = np.max(np.abs(mode-root @ (root.T @ mode_gradient)))
    diagnostics = {"model": "binomial_probit_laplace", "residual": bool(residual),
                   "training_rows": len(x), "training_unique_designs": len(np.unique(x, axis=0)),
                   "training_observations": int(np.sum(counts)),
                   "training_violations": int(np.sum(violations)),
                   "feature_count": features.shape[1], "feature_prior_coefficient_variance": feature_scale,
                   "residual_variance": 1. if residual else 0.,
                   "feature_amplitude_grid": list(amplitudes), "selected_feature_amplitude": amplitude,
                   "feature_amplitude_at_lower_boundary": fixed_feature_amplitude is None and amplitude == amplitudes[0],
                   "feature_amplitude_at_upper_boundary": fixed_feature_amplitude is None and amplitude == amplitudes[-1],
                   "selected_lengthscale": lengthscale, "candidates": tried,
                   "posterior_approximation": "Laplace at latent MAP; selected hyperparameters treated as fixed",
                   "mode_solver": ("Newton in whitened prior eigenspace; numerical null directions omitted" if residual
                                   else "Newton in whitened feature coefficient space"),
                   "prediction": "Phi(latent_mean / sqrt(1 + latent_variance))",
                   "maximum_mode_equation_error": float(mode_equation_error),
                   "maximum_training_latent_variance": float(np.max(training_variance)),
                   "converged": True}
    if fixed_feature_amplitude is not None:
        diagnostics["feature_amplitude_fixed"] = True
    return RiskModel(x.copy(), feature_scale, lengthscale, a, feature_coefficients, sqrt_w, factor, diagnostics)
