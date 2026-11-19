import numpy as np
from scipy.special import ndtri

from research_v4.diagnose_tan_objective_progress_branch import (
    _objective_progress_coordinate_points)
from research_v4.discrete import DiscreteDomain


class _Objective:
    def __init__(self, axis):
        self.axis = axis

    def predict(self, x):
        return {"mean": x[:, self.axis]}


class _Risk:
    def predict(self, x):
        probability = np.where(x[:, 1] >= .5, .001, .5)
        return {"probability": probability,
                "latent_mean": ndtri(probability),
                "latent_variance": np.zeros(len(x))}


def test_objective_branch_reaches_low_objective_region_despite_risk_model():
    domain = DiscreteDomain((range(3), range(3)))
    base = ((1, 1), (2, 1), (1, 2), (2, 2))
    added, diagnostics = _objective_progress_coordinate_points(
        domain, base, np.arange(4), set(base), np.array([0., 0.]),
        np.array([1., 1.]), (_Objective(0), _Objective(1)), _Risk(),
        np.array([1.1, 1.1]))
    assert (0, 0) in added
    assert diagnostics["coordinate_scans"] == 4*9*2*domain.dimension
    assert diagnostics["coordinate_added"] <= 64
    assert diagnostics["branch_final_retained"] >= 1
