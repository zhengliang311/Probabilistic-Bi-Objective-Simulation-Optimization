"""Gaussian location-scale working risk model fitted to continuous G responses.

Each physical response contributes its constraint value once. The implied
event B = 1{G > 0} is scored, never supplied as a second training response.
This is a working approximation to a black-box constraint distribution, not
an assumption that arbitrary simulation constraints are Gaussian.
"""

import numpy as np
from scipy.special import ndtr

from .objective_models import fit_objective


class ConstraintRiskModel:
    def __init__(self, gaussian):
        self.gaussian = gaussian
        self.diagnostics = gaussian.diagnostics

    def predict(self, x):
        fitted = self.gaussian.predict(x)
        mean = fitted["mean"]
        noise_variance = fitted["noise_variance"]
        predictive_variance = noise_variance + fitted["latent_variance"]
        return {
            **fitted,
            "predictive_variance": predictive_variance,
            "probability": ndtr(mean / np.sqrt(predictive_variance)),
            "plug_in_probability": ndtr(mean / np.sqrt(noise_variance)),
        }


def fit_constraint_risk(x, designs, g_values, *, residual=False,
                        heteroscedastic=False):
    """Fit on one chronological response prefix, grouped by physical design.

    ``x``, ``designs``, and ``g_values`` each have one entry per physical
    response. The caller supplies only responses preceding the prediction.
    ``probability`` integrates Gaussian mean uncertainty for next-response
    event scoring; ``plug_in_probability`` estimates physical event risk at
    fitted location and scale conditional on the fitted parameters.
    """
    x = np.asarray(x, dtype=float)
    g_values = np.asarray(g_values, dtype=float)
    if x.ndim != 2 or g_values.shape != (len(x),) or len(designs) != len(x):
        raise ValueError("one normalized coordinate, design and G value per response are required")
    if not np.isfinite(x).all() or not np.isfinite(g_values).all():
        raise ValueError("coordinates and G values must be finite")

    groups = {}
    for coordinate, design, g in zip(x, designs, g_values):
        key = tuple(design)
        if key not in groups:
            groups[key] = [coordinate, 0, 0., 0.]
        item = groups[key]
        if not np.array_equal(item[0], coordinate):
            raise ValueError("one physical design has inconsistent normalized coordinates")
        item[1] += 1
        delta = g - item[2]
        item[2] += delta / item[1]
        item[3] += delta * (g - item[2])

    grouped = list(groups.values())
    gaussian = fit_objective(
        np.asarray([item[0] for item in grouped]),
        np.asarray([item[1] for item in grouped]),
        np.asarray([item[2] for item in grouped]),
        np.asarray([item[3] for item in grouped]),
        residual=residual, heteroscedastic=heteroscedastic)
    return ConstraintRiskModel(gaussian)
