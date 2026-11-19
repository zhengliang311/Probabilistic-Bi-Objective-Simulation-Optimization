"""Replicated Gaussian working models; empirical Bayes / log-variance MAP.

The feature and residual kernels are conditioned jointly. Predictions condition
on fitted hyperparameters and the fitted noise field, not their full posterior.
"""

import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.optimize import OptimizeResult, minimize, minimize_scalar
from scipy.spatial.distance import cdist

from .features import matern52, tan_features


def replicated_gaussian_nll(means, counts, sse, kernel, noise, gradient=False):
    """Full raw-response marginal likelihood from grouped sufficient statistics.

    means are centered at the chosen prior mean. The log(counts) term retains
    the change of density between group means and orthonormal group contrasts.
    If requested, return derivatives with respect to K and log(noise).
    """
    means, counts, sse, noise = map(np.asarray, (means, counts, sse, noise))
    covariance = kernel + np.diag(noise / counts)
    factor = cho_factor(covariance, lower=True, check_finite=False)
    alpha = cho_solve(factor, means, check_finite=False)
    value = 0.5 * (means @ alpha + 2 * np.log(np.diag(factor[0])).sum()
                   + counts.sum() * np.log(2 * np.pi)
                   + np.sum(np.log(counts) + (counts - 1) * np.log(noise) + sse / noise))
    if not gradient:
        return float(value)
    score = cho_solve(factor, np.eye(len(means)), check_finite=False) - np.outer(alpha, alpha)
    log_noise_gradient = 0.5 * (np.diag(score) * noise / counts + counts - 1 - sse / noise)
    return float(value), score / 2, log_noise_gradient


class _FitProblem:
    def __init__(self, x, counts, means, sse, residual, heteroscedastic, *, ard=False,
                 residual_kernel="isotropic"):
        self.x = np.asarray(x, dtype=float)
        counts, means, sse = (np.asarray(a, dtype=float) for a in (counts, means, sse))
        if self.x.ndim != 2 or not len(self.x) or any(a.shape != (len(self.x),) for a in (counts, means, sse)):
            raise ValueError("x must have one row per grouped count, mean and SSE")
        if not all(np.isfinite(a).all() for a in (self.x, counts, means, sse)):
            raise ValueError("training data must be finite")
        if np.any((self.x < 0) | (self.x > 1)) or len(np.unique(self.x, axis=0)) != len(self.x):
            raise ValueError("x must contain distinct normalized designs")
        if np.any(counts < 1) or np.any(counts != np.floor(counts)) or np.any(sse < 0):
            raise ValueError("positive integer counts and nonnegative SSE are required")
        degrees = np.sum(counts - 1)
        if degrees <= 0 or sse.sum() <= 0:
            raise ValueError("this first model requires positive within-design replicate variance")
        self.counts = counts
        pooled = sse.sum() / degrees
        self.offset = np.average(means, weights=counts)
        self.scale = np.sqrt(max(np.var(means), pooled))
        self.means = (means - self.offset) / self.scale
        self.sse = sse / self.scale ** 2
        self.base_noise = pooled / self.scale ** 2
        if residual_kernel not in ("isotropic", "additive"):
            raise ValueError("residual_kernel must be 'isotropic' or 'additive'")
        if residual_kernel == "additive" and (not residual or ard):
            raise ValueError("additive residual requires residual=True and a shared lengthscale")
        self.residual, self.heteroscedastic = bool(residual), bool(heteroscedastic)
        self.residual_kernel = residual_kernel
        self.ard = bool(ard and residual)
        phi = tan_features(self.x)
        self.feature_gram = phi @ phi.T / phi.shape[1]
        self.distance = np.sqrt(5) * cdist(self.x, self.x)
        self.names = ["log_feature_variance"]
        self.initial = [np.log(0.5)]
        self.bounds = [(-14, 8)]
        if residual:
            length_names = ([f"log_residual_lengthscale_{j}" for j in range(self.x.shape[1])]
                            if self.ard else ["log_residual_lengthscale"])
            self.names += ["log_residual_variance"] + length_names
            self.initial += [np.log(0.5)] * (1 + len(length_names))
            self.bounds += [(-14, 8)] + [(np.log(0.03), np.log(3))] * len(length_names)
            if self.ard:
                self.coordinate_squared_distance = 5 * (self.x[:, None, :] - self.x[None, :, :]) ** 2
        self.kernel_parameters = len(self.initial)
        if heteroscedastic:
            # Independent, fixed-scale regularization for the log-noise field.
            self.noise_lengthscale, self.noise_nugget = 0.5, 1e-8
            self.noise_cholesky = np.linalg.cholesky(self.noise_kernel(self.x, self.x))
            self.names += [f"white_log_noise_{i}" for i in range(len(self.x))]
            self.initial += [0.0] * len(self.x)
            self.bounds += [(-8, 8)] * len(self.x)

    def noise_kernel(self, x, z):
        same = np.all(np.asarray(x)[:, None, :] == np.asarray(z)[None, :, :], axis=2)
        return matern52(x, z, self.noise_lengthscale) + self.noise_nugget * same

    def residual_covariance(self, x, z, lengthscale):
        if self.residual_kernel == "isotropic":
            return matern52(x, z, lengthscale)
        x, z = (np.atleast_2d(np.asarray(a, dtype=float)) for a in (x, z))
        return sum(matern52(x[:, j:j + 1], z[:, j:j + 1], lengthscale)
                   for j in range(x.shape[1])) / x.shape[1]

    def residual_length_derivative(self, residual_variance, lengthscale):
        if self.ard:
            squared = self.coordinate_squared_distance / lengthscale ** 2
            distance = np.sqrt(np.sum(squared, axis=2))
            common = residual_variance * (1 + distance) * np.exp(-distance) / 3
            return common[:, :, None] * squared
        if self.residual_kernel == "additive":
            distance = np.sqrt(5) * np.abs(self.x[:, None, :] - self.x[None, :, :]) / lengthscale
            return residual_variance * np.mean(distance ** 2 * (1 + distance)
                                               * np.exp(-distance) / 3, axis=2)
        distance = self.distance / lengthscale
        return residual_variance * distance ** 2 * (1 + distance) * np.exp(-distance) / 3

    def unpack(self, parameters):
        feature_variance = np.exp(parameters[0])
        residual_variance, lengthscale = (np.exp(parameters[1:3]) if self.residual else (0.0, 1.0))
        if self.ard:
            lengthscale = np.exp(parameters[2:self.kernel_parameters])
        log_noise = (self.noise_cholesky @ parameters[self.kernel_parameters:]
                     if self.heteroscedastic else np.zeros(len(self.x)))
        noise = self.base_noise * np.exp(log_noise)
        return feature_variance, residual_variance, lengthscale, noise

    def loss(self, parameters):
        sf, sr, lengthscale, noise = self.unpack(parameters)
        feature = sf * self.feature_gram
        residual = sr * self.residual_covariance(self.x, self.x, lengthscale)
        value, kernel_score, noise_score = replicated_gaussian_nll(
            self.means, self.counts, self.sse, feature + residual, noise, gradient=True)
        derivatives = [np.sum(kernel_score * feature)]
        if self.residual:
            derivatives.append(np.sum(kernel_score * residual))
            length_derivative = self.residual_length_derivative(sr, lengthscale)
            if self.ard:
                derivatives.extend(np.sum(kernel_score[:, :, None] * length_derivative, axis=(0, 1)))
            else:
                derivatives.append(np.sum(kernel_score * length_derivative))
        if self.heteroscedastic:
            white = parameters[self.kernel_parameters:]
            value += 0.5 * (white @ white)
            derivatives.extend(self.noise_cholesky.T @ noise_score + white)
        return value, np.asarray(derivatives)


class _ObjectiveModel:
    def __init__(self, training, parameters, diagnostics):
        self.training = training
        self.parameters = np.asarray(parameters, dtype=float).copy()
        self.feature_variance, self.residual_variance, self.lengthscale, self.noise = training.unpack(parameters)
        kernel = self.kernel(training.x, training.x)
        self.factor = cho_factor(kernel + np.diag(self.noise / training.counts), lower=True)
        self.alpha = cho_solve(self.factor, training.means)
        if training.heteroscedastic:
            self.noise_weights = solve_triangular(training.noise_cholesky.T,
                                                  parameters[training.kernel_parameters:], lower=False)
        self.diagnostics = diagnostics

    def kernel(self, x, z):
        px, pz = tan_features(x), tan_features(z)
        return (self.feature_variance * (px @ pz.T) / px.shape[1]
                + self.residual_variance * self.training.residual_covariance(x, z, self.lengthscale))

    def predict(self, x_new):
        x_new = np.atleast_2d(np.asarray(x_new, dtype=float))
        training = self.training
        if x_new.shape[1] != training.x.shape[1] or not np.isfinite(x_new).all():
            raise ValueError("prediction coordinates have the wrong dimension or are nonfinite")
        cross = self.kernel(x_new, training.x)
        prior = self.kernel(x_new, x_new)
        covariance = prior - cross @ cho_solve(self.factor, cross.T)
        covariance = (covariance + covariance.T) / 2
        diagonal = np.diag(covariance)
        if np.any(diagonal < -1e-8 * max(1.0, np.max(np.diag(prior)))):
            raise FloatingPointError("materially negative posterior variance")
        np.fill_diagonal(covariance, np.maximum(diagonal, 0.0))
        noise = np.full(len(x_new), training.base_noise)
        if training.heteroscedastic:
            noise *= np.exp(training.noise_kernel(x_new, training.x) @ self.noise_weights)
        return {
            "mean": training.offset + training.scale * (cross @ self.alpha),
            "latent_variance": training.scale ** 2 * np.diag(covariance),
            "noise_variance": training.scale ** 2 * noise,
            "covariance": training.scale ** 2 * covariance,
        }


def _feature_scale_likelihood(training):
    """The same feature-only likelihood via a whitened low-rank SVD.

    Keep the amplitude-independent constant out of scalar minimization. The
    orthogonal residual norm avoids subtracting two nearly equal quadratics.
    """
    noise = np.full(len(training.x), training.base_noise)
    diagonal = noise / training.counts
    phi = tan_features(training.x)
    basis = phi / np.sqrt(phi.shape[1] * diagonal[:, None])
    u, singular, _ = np.linalg.svd(basis, full_matrices=False)
    y = training.means / np.sqrt(diagonal)
    projected = u.T @ y
    orthogonal = y - u @ projected
    constant = 0.5 * (orthogonal @ orthogonal + np.log(diagonal).sum()
                      + training.counts.sum() * np.log(2 * np.pi)
                      + np.sum(np.log(training.counts) + (training.counts - 1) * np.log(noise)
                               + training.sse / noise))

    def evaluate(log_scale):
        eigenvalues = np.exp(log_scale) * singular ** 2
        ratio = projected ** 2 / (1 + eigenvalues)
        value = 0.5 * np.sum(np.log1p(eigenvalues) + ratio)
        derivative = 0.5 * np.sum(eigenvalues / (1 + eigenvalues) * (1 - ratio))
        return float(value), float(derivative)

    return float(constant), evaluate


def _constant_noise_residual_likelihood(training):
    """Equivalent likelihood with feature directions whitened by residual noise.

    Large fitted feature amplitudes can make dense feature-plus-residual
    covariance factorization too inaccurate for a near-optimum line search.
    Factor the residual covariance plus observation noise first, then use the
    small feature SVD for its determinant and quadratic form. The feature
    amplitude derivative is evaluated in those coordinates as well.
    """
    phi = tan_features(training.x)
    noise = np.full(len(training.x), training.base_noise)
    constant = .5 * (training.counts.sum() * np.log(2 * np.pi)
                      + np.sum(np.log(training.counts) + (training.counts - 1) * np.log(noise)
                               + training.sse / noise))

    def evaluate(parameters):
        sf, sr, lengthscale, noise = training.unpack(parameters)
        residual = sr * training.residual_covariance(training.x, training.x, lengthscale)
        factor = cho_factor(residual + np.diag(noise / training.counts), lower=True, check_finite=False)
        white_features = solve_triangular(factor[0], np.sqrt(sf / phi.shape[1]) * phi, lower=True)
        u, singular, _ = np.linalg.svd(white_features, full_matrices=False)
        white_y = solve_triangular(factor[0], training.means, lower=True)
        projected = u.T @ white_y
        orthogonal = white_y - u @ projected
        eigenvalues = singular ** 2
        filtered = orthogonal + u @ (projected / (1 + eigenvalues))
        alpha = solve_triangular(factor[0].T, filtered, lower=False)
        z = solve_triangular(factor[0].T, u, lower=False)
        inverse = cho_solve(factor, np.eye(len(training.x)), check_finite=False)
        inverse -= (z * (eigenvalues / (1 + eigenvalues))) @ z.T
        score = .5 * (inverse - np.outer(alpha, alpha))
        value = .5 * (orthogonal @ orthogonal + np.sum(projected ** 2 / (1 + eigenvalues))
                      + 2 * np.log(np.diag(factor[0])).sum() + np.log1p(eigenvalues).sum())
        derivatives = [.5 * np.sum(eigenvalues / (1 + eigenvalues)
                                   - eigenvalues * projected ** 2 / (1 + eigenvalues) ** 2),
                       np.sum(score * residual)]
        length_derivative = training.residual_length_derivative(sr, lengthscale)
        if training.ard:
            derivatives.extend(np.sum(score[:, :, None] * length_derivative, axis=(0, 1)))
        else:
            derivatives.append(np.sum(score * length_derivative))
        return float(value), np.asarray(derivatives)

    return float(constant), evaluate


def _one_newton_score_step(loss, result, bounds, gtol=1e-5):
    """One local score refinement after an abnormal near-optimum line search.

    The active bound coordinates stay fixed. A positive free-coordinate
    Hessian, feasible Newton step and the original projected-score tolerance
    are required. Return the original failure if this single step cannot
    establish stationarity; there is no repeated rescue loop.
    """
    parameters = np.asarray(result.x)
    value, gradient = loss(parameters)
    lower, upper = np.asarray(bounds).T
    active = ((parameters <= lower + 1e-7) & (gradient > 0)
              | (parameters >= upper - 1e-7) & (gradient < 0))
    free = np.flatnonzero(~active)
    details = {"method": "one free-coordinate Newton score step", "converged": False,
               "initial_projected_gradient_inf_norm": float(np.max(np.abs(np.where(active, 0., gradient)))),
               "function_evaluations": 1}
    if not len(free):
        details["message"] = "no free coordinate for a Newton step"
        return result, details
    columns = []
    for j in free:
        width = min(1e-4, (parameters[j]-lower[j])/2, (upper[j]-parameters[j])/2)
        if width <= 0:
            details["message"] = "free coordinate lacks an interior central difference"
            return result, details
        step = np.zeros(len(parameters)); step[j] = width
        columns.append((loss(parameters+step)[1][free]-loss(parameters-step)[1][free])/(2*width))
        details["function_evaluations"] += 2
    hessian = np.column_stack(columns)
    hessian = .5*(hessian+hessian.T)
    details["minimum_free_hessian_eigenvalue"] = float(np.linalg.eigvalsh(hessian).min())
    if details["minimum_free_hessian_eigenvalue"] <= 0:
        details["message"] = "free-coordinate Hessian is not positive definite"
        return result, details
    candidate = parameters.copy()
    candidate[free] -= np.linalg.solve(hessian, gradient[free])
    if np.any(candidate < lower) or np.any(candidate > upper):
        details["message"] = "Newton step crosses a parameter bound"
        return result, details
    new_value, new_gradient = loss(candidate)
    details["function_evaluations"] += 1
    new_active = ((candidate <= lower + 1e-7) & (new_gradient > 0)
                  | (candidate >= upper - 1e-7) & (new_gradient < 0))
    norm = float(np.max(np.abs(np.where(new_active, 0., new_gradient))))
    details.update(projected_gradient_inf_norm=norm, objective_change=float(new_value-value),
                   maximum_parameter_step=float(np.max(np.abs(candidate-parameters))))
    if norm > gtol:
        details["message"] = "one Newton step did not meet the original score tolerance"
        return result, details
    details.update(converged=True, message="original projected-score tolerance met")
    polished = OptimizeResult(x=candidate, fun=new_value, jac=new_gradient, success=True,
                               message="CONVERGENCE: PROJECTED GRADIENT <= PGTOL AFTER ONE NEWTON SCORE STEP",
                               nit=result.nit+1, nfev=result.nfev+details["function_evaluations"])
    return polished, details


def fit_objective(x, counts, means, sse, residual: bool, heteroscedastic: bool = False, *, ard: bool = False,
                  residual_kernel: str = "isotropic"):
    """Fit one objective using only its grouped training observations.

    Constant noise is the pooled within-design estimate, held fixed during
    mean-kernel fitting. Heteroscedastic noise uses the full replicated Gaussian
    likelihood plus a whitened Gaussian prior on log-variance deviations.
    """
    training = _FitProblem(x, counts, means, sse, residual, heteroscedastic, ard=ard,
                           residual_kernel=residual_kernel)
    optimizer_attempts = []
    if not residual and not heteroscedastic:
        constant, scalar_loss = _feature_scale_likelihood(training)
        lo, hi = training.bounds[0]
        result = minimize_scalar(lambda p: scalar_loss(p)[0], bounds=(lo, hi), method="bounded",
                                 options={"xatol": 1e-10, "maxiter": 150})
        best_value, best_x = min([(result.fun, result.x), (scalar_loss(lo)[0], lo), (scalar_loss(hi)[0], hi)])
        result.x = np.array([best_x])
        result.nfev += 2
        value, gradient = constant + best_value, np.array([scalar_loss(best_x)[1]])
        optimizer_method = "bounded scalar on whitened low-rank feature likelihood"
    else:
        if not heteroscedastic:
            constant, loss = _constant_noise_residual_likelihood(training)
            optimizer_method = "L-BFGS-B on residual-whitened feature likelihood"
        else:
            constant, loss = 0., training.loss
            optimizer_method = "L-BFGS-B"
        result = minimize(loss, np.asarray(training.initial), jac=True, method="L-BFGS-B",
                          bounds=training.bounds,
                          options={"maxiter": 350, "maxls": 30, "ftol": 1e-10, "gtol": 1e-5})
        if not heteroscedastic and not result.success and str(result.message).startswith("ABNORMAL"):
            optimizer_attempts.append({"method": optimizer_method, "converged": False,
                                       "message": str(result.message), "iterations": int(result.nit),
                                       "function_evaluations": int(result.nfev)})
            result, refinement = _one_newton_score_step(loss, result, training.bounds)
            optimizer_attempts.append(refinement)
            if refinement["converged"]:
                optimizer_method += "; one local Newton score refinement"
        value, gradient = loss(result.x)
        value += constant
    at_bound, projected = [], gradient.copy()
    for i, (lo, hi) in enumerate(training.bounds):
        if result.x[i] <= lo + 1e-7 or result.x[i] >= hi - 1e-7:
            at_bound.append(training.names[i])
        if (result.x[i] <= lo + 1e-7 and gradient[i] > 0) or (result.x[i] >= hi - 1e-7 and gradient[i] < 0):
            projected[i] = 0
    sf, sr, lengthscale, noise = training.unpack(result.x)
    diagnostics = {
        "model_update": "full refit",
        "converged": bool(result.success), "optimizer_message": str(result.message),
        "optimizer_method": optimizer_method,
        "iterations": int(result.nit), "function_evaluations": int(result.nfev),
        "projected_gradient_inf_norm": float(np.max(np.abs(projected))),
        "parameters_at_bounds": at_bound, "scaled_negative_log_posterior": float(value),
        "training_designs": len(training.x), "training_replicates": int(training.counts.sum()),
        "feature_variance": float(sf * training.scale ** 2),
        "residual_variance": float(sr * training.scale ** 2),
        "residual_lengthscale": lengthscale.tolist() if training.ard else float(lengthscale), "ard": training.ard,
        "residual_kernel": training.residual_kernel,
        "feature_normalization": "kernel divided by number of Tan features",
        "output_offset": float(training.offset), "output_scale": float(training.scale),
        "pooled_within_noise_variance": float(training.base_noise * training.scale ** 2),
        "fitted_noise_range": [float(noise.min() * training.scale ** 2), float(noise.max() * training.scale ** 2)],
        "noise_model": "regularized log-variance MAP" if heteroscedastic else "fixed pooled within-design variance",
        "prediction_approximation": "conditional on fitted kernel, noise, empirical offset and scale; hyperparameter/noise-field uncertainty omitted",
    }
    if heteroscedastic:
        diagnostics.update(noise_lengthscale=training.noise_lengthscale, noise_log_variance_prior=1.0,
                           noise_prior_nugget=training.noise_nugget,
                           noise_prediction="exp of conditional log-field mean; empirical pooled prior center")
    if optimizer_attempts:
        diagnostics["optimizer_attempts"] = optimizer_attempts
    return _ObjectiveModel(training, result.x, diagnostics)


def update_objective(previous, x, counts, means, sse, refit=False):
    """Condition on all current groups, optionally refitting hyperparameters.

    Between full refits the empirical offset, output scale, physical kernel
    amplitudes, lengthscales and pooled noise variance all stay fixed. New
    means and counts still enter the Gaussian conditioning exactly; SSE is
    retained for the next full fit. The current pooled estimate is reported
    separately. This first sequential implementation uses constant noise.
    """
    old = previous.training
    if refit:
        return fit_objective(x, counts, means, sse, old.residual, old.heteroscedastic, ard=old.ard,
                             residual_kernel=old.residual_kernel)
    if old.heteroscedastic:
        raise ValueError("fixed-parameter sequential conditioning currently requires constant noise")
    training = _FitProblem(x, counts, means, sse, old.residual, False, ard=old.ard,
                           residual_kernel=old.residual_kernel)
    if training.x.shape[1] != old.x.shape[1]:
        raise ValueError("sequential designs must retain the input dimension")
    current_pooled = training.base_noise * training.scale ** 2
    training.offset, training.scale = old.offset, old.scale
    training.means = (np.asarray(means, dtype=float) - old.offset) / old.scale
    training.sse = np.asarray(sse, dtype=float) / old.scale ** 2
    training.base_noise = old.base_noise
    diagnostics = dict(previous.diagnostics)
    diagnostics.update(
        model_update="condition all observations at previous fitted parameters",
        training_designs=len(training.x), training_replicates=int(training.counts.sum()),
        current_pooled_within_noise_variance=float(current_pooled),
        parameter_fit_training_designs=previous.diagnostics.get("parameter_fit_training_designs", len(old.x)),
        parameter_fit_training_replicates=previous.diagnostics.get(
            "parameter_fit_training_replicates", int(old.counts.sum())),
    )
    return _ObjectiveModel(training, previous.parameters, diagnostics)
