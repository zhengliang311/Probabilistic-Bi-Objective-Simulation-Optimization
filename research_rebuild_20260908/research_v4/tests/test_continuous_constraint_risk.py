"""Constraint-G grouping and predictive event probability."""

import numpy as np
import pytest
from scipy.special import ndtr

from research_v4 import continuous_constraint_risk as risk


def test_each_g_response_enters_one_grouped_gaussian_fit(monkeypatch):
    fitted = {}

    class Gaussian:
        diagnostics = {"converged": True}

        def predict(self, x):
            return {"mean": np.array([-0.1, 0.2]),
                    "latent_variance": np.array([0.04, 0.01]),
                    "noise_variance": np.array([0.09, 0.16])}

    def fake_fit(x, counts, means, sse, *, residual, heteroscedastic):
        fitted.update(x=x, counts=counts, means=means, sse=sse,
                      residual=residual, heteroscedastic=heteroscedastic)
        return Gaussian()

    monkeypatch.setattr(risk, "fit_objective", fake_fit)
    x = np.array([[0.], [1.], [0.], [0.5], [1.]])
    designs = [(0,), (2,), (0,), (1,), (2,)]
    model = risk.fit_constraint_risk(x, designs, [-2., 3., 0., 1., 5.],
                                     residual=True, heteroscedastic=True)
    np.testing.assert_array_equal(fitted["x"], [[0.], [1.], [.5]])
    np.testing.assert_array_equal(fitted["counts"], [2, 2, 1])
    np.testing.assert_allclose(fitted["means"], [-1., 4., 1.])
    np.testing.assert_allclose(fitted["sse"], [2., 2., 0.])
    assert fitted["residual"] and fitted["heteroscedastic"]
    prediction = model.predict([[.1], [.9]])
    np.testing.assert_allclose(prediction["predictive_variance"], [.13, .17])
    np.testing.assert_allclose(prediction["probability"],
                               ndtr(np.array([-.1, .2]) / np.sqrt([.13, .17])))
    np.testing.assert_allclose(prediction["plug_in_probability"],
                               ndtr(np.array([-.1, .2]) / np.sqrt([.09, .16])))
    assert model.diagnostics["converged"]


@pytest.mark.parametrize("heteroscedastic", [False, True])
def test_real_location_scale_fit_predicts_event_from_continuous_g(heteroscedastic):
    levels = np.linspace(0, 1, 7)
    x = np.repeat(levels, 8)[:, None]
    designs = [(i,) for i in np.repeat(np.arange(7), 8)]
    errors = np.tile([-1.3, -.8, -.5, -.2, .2, .5, .8, 1.3], 7)
    g = -.25 + .6 * x[:, 0] + (.05 + .1 * x[:, 0]) * errors
    model = risk.fit_constraint_risk(x, designs, g, heteroscedastic=heteroscedastic)
    prediction = model.predict([[0.], [1.]])
    assert model.diagnostics["training_replicates"] == len(g)
    assert model.diagnostics["training_designs"] == 7
    assert model.diagnostics["converged"]
    assert prediction["probability"][0] < prediction["probability"][1]
    assert np.all((prediction["probability"] >= 0) & (prediction["probability"] <= 1))
    np.testing.assert_allclose(prediction["probability"],
                               ndtr(prediction["mean"] /
                                    np.sqrt(prediction["latent_variance"] +
                                            prediction["noise_variance"])))
