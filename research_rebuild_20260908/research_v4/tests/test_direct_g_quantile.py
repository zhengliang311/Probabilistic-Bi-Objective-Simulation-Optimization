"""Targeted checks for the raw-response conditional G quantile fit."""

import numpy as np

from research_v4.direct_g_quantile import fit_direct_g_quantile_95


def test_each_physical_replication_has_one_pinball_term():
    x = np.zeros((21, 5))
    designs = [(0, 0, 0, 0, 0)] * 21
    first = fit_direct_g_quantile_95(x, designs, np.r_[np.zeros(20), 1.])
    assert np.isclose(first.predict([[0] * 5])["quantile_95"][0], 0.)
    assert first.diagnostics["training_responses"] == 21
    assert first.diagnostics["distinct_designs"] == 1

    # The additional 1 is a new physical response, not a copy weight applied
    # to the one already present. Its pinball term changes the empirical q95.
    second = fit_direct_g_quantile_95(
        np.vstack((x, x[0])), designs + [designs[0]], np.r_[np.zeros(20), 1., 1.])
    assert np.isclose(second.predict([[0] * 5])["quantile_95"][0], 1.)


def test_shared_tan_features_fit_design_dependent_tail_without_gaussian_scale():
    low, high = np.zeros((40, 5)), np.zeros((40, 5))
    high[:, 0] = 1.
    x = np.vstack((low, high))
    designs = [(0, 0, 0, 0, 0)] * 40 + [(1, 0, 0, 0, 0)] * 40
    g = np.r_[np.zeros(36), np.ones(4), np.zeros(36), np.full(4, 2.)]
    model = fit_direct_g_quantile_95(x, designs, g)
    predictions = model.predict([[0] * 5, [0.5, 0, 0, 0, 0], [1, 0, 0, 0, 0]])
    assert set(predictions) == {"quantile_95"}
    np.testing.assert_allclose(predictions["quantile_95"][[0, 2]], [1., 2.])
    assert 1. < predictions["quantile_95"][1] < 2.
    assert model.diagnostics["parameter_uncertainty"] == "not_estimated"
