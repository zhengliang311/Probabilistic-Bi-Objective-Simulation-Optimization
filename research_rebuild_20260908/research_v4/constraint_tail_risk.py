"""Empirical upper-tail calibration for a fitted heteroscedastic G model.

The physical chance constraint is P(G > 0 | x) <= .05.  The location and
scale model is a working approximation; pooling standardized innovations
across designs additionally assumes a common residual shape.  The empirical
calibration below has no finite-sample conditional coverage guarantee.
"""

import numpy as np

from .continuous_constraint_risk import fit_constraint_risk


def initial_oof_standardized_residuals(x, designs, g_values, *, folds=4):
    """Return one out-of-fold standardized residual per physical response.

    Folds are assigned in first-appearance order of *designs*, so every
    replication of a design is excluded from its own location/scale fit.
    Responses, rather than designs, are equally weighted in the pooled tail:
    each replication supplies a distinct simulator innovation.
    """
    x = np.asarray(x, dtype=float)
    g_values = np.asarray(g_values, dtype=float)
    design_keys = [tuple(design) for design in designs]
    if x.ndim != 2 or g_values.shape != (len(x),) or len(design_keys) != len(x):
        raise ValueError("x, designs and G must have one entry per response")
    if folds != 4:
        raise ValueError("the initial design calibration uses four fixed folds")

    first_order = dict.fromkeys(design_keys)
    if len(first_order) < 8:
        raise ValueError("four-fold calibration requires at least eight designs")
    fold_by_design = {design: i % folds for i, design in enumerate(first_order)}
    fold_index = np.asarray([fold_by_design[design] for design in design_keys])
    residuals = np.empty(len(g_values), dtype=float)

    for fold in range(folds):
        held_out = fold_index == fold
        fitted = fit_constraint_risk(
            x[~held_out], [design for design, excluded in zip(design_keys, held_out)
                           if not excluded], g_values[~held_out],
            residual=False, heteroscedastic=True)
        prediction = fitted.predict(x[held_out])
        residuals[held_out] = (
            g_values[held_out] - prediction["mean"]
        ) / np.sqrt(prediction["noise_variance"])

    if not np.isfinite(residuals).all():
        raise FloatingPointError("the out-of-fold standardized residuals are nonfinite")
    return residuals


def tail_predict(mean, noise_scale, standardized_residuals):
    """Predict the physical 95th G quantile and next-response event risk.

    The quantile uses NumPy's fixed linear interpolation.  The empirical
    event rate uses add-one smoothing to keep proper scores finite; it is
    neither a confidence bound nor a posterior feasibility probability.
    """
    mean = np.asarray(mean, dtype=float)
    noise_scale = np.asarray(noise_scale, dtype=float)
    residuals = np.asarray(standardized_residuals, dtype=float)
    if (residuals.ndim != 1 or not len(residuals)
            or not np.isfinite(residuals).all()):
        raise ValueError("a nonempty finite one-dimensional residual pool is required")
    if (not np.isfinite(mean).all() or not np.isfinite(noise_scale).all()
            or np.any(noise_scale <= 0)):
        raise ValueError("the fitted mean and positive noise scale must be finite")
    mean, noise_scale = np.broadcast_arrays(mean, noise_scale)
    kappa = float(np.quantile(residuals, .95, method="linear"))
    threshold = -mean / noise_scale
    events = np.count_nonzero(residuals > threshold[..., None], axis=-1)
    return {
        "quantile_95": mean + noise_scale * kappa,
        "event_probability": (events + 1) / (len(residuals) + 2),
        "residual_quantile_95": kappa,
        "residual_count": len(residuals),
    }


def append_prequential_residual(standardized_residuals, observed_g, mean, noise_scale):
    """Append one innovation scored against the *pre-response* fitted model."""
    residuals = np.asarray(standardized_residuals, dtype=float)
    if residuals.ndim != 1 or not np.isfinite(residuals).all():
        raise ValueError("the residual pool must be a finite one-dimensional array")
    if not np.isfinite([observed_g, mean, noise_scale]).all() or noise_scale <= 0:
        raise ValueError("G, its pre-response mean and positive scale must be finite")
    return np.append(residuals, (observed_g - mean) / noise_scale)
