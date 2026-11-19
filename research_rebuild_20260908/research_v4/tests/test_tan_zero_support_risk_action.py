"""The fast raw-G fantasy calculation must match one exact posterior update."""

import numpy as np

from research_v4.diagnose_tan_zero_support_risk_action import (
    information_gain, q_after_raw_g_fantasies)
from research_v4.shrunk_hetero_constraint import ShrunkHeteroConstraint


def test_fantasy_q_matches_model_update_and_information_is_nonnegative():
    gamma = np.array([[np.log(.25), .2, 0., 0., 0., 0.],
                      [np.log(.65), -.1, .1, 0., 0., 0.]])
    means = np.zeros((2, 11))
    means[:, 0] = [-.4, -.2]
    covariance = np.repeat((np.eye(11)*.03)[None], 2, axis=0)
    model = ShrunkHeteroConstraint(gamma, np.array([.35, .65]), means,
                                   covariance, .1, 1.4, 12, {})
    targets = np.array([[0., 0., 0., 0., 0.], [1., .2, 0., 0., 0.]])
    action = np.array([.5, .3, .1, 0., 0.])
    raw_g = np.array([-.6, -.1, .4, .9])
    standardized = (raw_g-model.response_center)/model.response_scale
    actual = q_after_raw_g_fantasies(model, targets, action, standardized)
    expected = [model.update_with_raw_g(action[None], value).summarize(targets)[
        "posterior_feasibility_probability"] for value in raw_g]
    np.testing.assert_allclose(actual, expected, atol=1e-12)
    score = information_gain(model, targets, action, np.array([.7, .3]),
                             np.random.default_rng(54), n_fantasies=200)
    assert score["estimate"] > 0.
    assert score["mcse"] > 0.
    np.testing.assert_allclose(score["fantasy_mean_q"], score["prior_q"], atol=.08)
