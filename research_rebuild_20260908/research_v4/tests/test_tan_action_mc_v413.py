"""Weighted fantasies preserve the target expectation and old equal-weight path."""

from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.special import ndtr

from research_v4 import diagnose_tan_action_mc_crossed as prior
from research_v4 import diagnose_tan_action_mc_v413 as diagnostic
from research_v4.g0_continuous_kg_pilot import (
    augment_continuous_with_incumbent, continuous_path_kg,
    evaluate_continuous_sets,
)


def _toy():
    return {
        "objective_means": np.asarray([[.5, .5], [.55, .55]]),
        "objective_covariances": np.asarray([np.eye(2)*.25, np.eye(2)*.25]),
        "noise_variances": np.full((2, 2), .05),
        "risk_mean": np.full(2, -4.),
        "risk_covariance": np.eye(2)*.04,
        "action_indices": np.asarray([1, 0]),
        "reference": (2., 2.),
    }


def _single_fantasy(saved, j):
    one = deepcopy(saved)
    one.pop("fantasy_weights", None)
    one.pop("fantasy_outer_standard_error", None)
    one["n_fantasies"] = 1
    for row in one["actions"]:
        for key in ("fantasy_objective_observations",
                    "fantasy_g_observations", "selected_indices"):
            row[key] = [row[key][j]]
    return one


def test_fixed_tail_strata_have_correct_mass_and_normal_target():
    assert len(set(diagnostic.ALL_ROLE_STREAMS.values())) == len(
        diagnostic.ALL_ROLE_STREAMS)
    first = diagnostic.weighted_fantasy_draws("F4")
    second = diagnostic.weighted_fantasy_draws("F5")
    for draw in (first, second):
        strata = draw["stratum_by_fantasy"]
        u = draw["risk_uniforms"]
        weights = draw["fantasy_weights"]
        assert draw["objective_normals"].shape == (16, 2)
        assert np.count_nonzero(strata == 0) == 12
        assert np.count_nonzero(strata == 1) == 4
        assert np.all((u[strata == 0] >= 0.) & (u[strata == 0] < .95))
        assert np.all((u[strata == 1] > .95) & (u[strata == 1] < 1.))
        np.testing.assert_allclose(ndtr(draw["risk_normals"]), u, atol=1e-15)
        np.testing.assert_allclose(weights[strata == 0], .95/12)
        np.testing.assert_allclose(weights[strata == 1], .05/4)
        assert weights.sum() == pytest.approx(1.)
        # An exact simple-function integral is preserved by the fixed masses.
        assert weights @ (u > .95).astype(float) == pytest.approx(.05)
    assert not np.array_equal(first["risk_uniforms"], second["risk_uniforms"])
    # Conditional means of f(u)=u integrate to the original U(0,1) mean.
    assert .95*(.95/2) + .05*((.95+1.)/2) == pytest.approx(.5)


def test_weighted_selection_and_evaluation_use_same_fantasy_weights():
    parameters = _toy()
    s = prior._selection_draws(parameters, "B", "S0", n_paths=8)
    f = prior._fantasy_draws("B", "F0", n_fantasies=4)
    e = prior._evaluation_draws(parameters, "B", "E0", n_paths=16)
    weights = np.asarray([.7, .1, .1, .1])
    settings = {"max_selected": 1, "n_validation": 512,
                "alpha": .05, "delta": .05}
    common = dict(
        **parameters, selection_rng=None, fantasy_rng=None, sigma=1.,
        n_paths=8, n_fantasies=4, selection_draws=s, fantasy_draws=f,
        **settings)
    old = continuous_path_kg(**common)
    equal_weight = continuous_path_kg(
        **common, fantasy_weights=np.full(4, .25))
    weighted = continuous_path_kg(**common, fantasy_weights=weights)
    assert "fantasy_weights" not in old
    assert old["actions"][0]["paired_gain_standard_error"] is not None
    for old_row, equal_row in zip(old["actions"], equal_weight["actions"]):
        assert equal_row["paired_gain"] == pytest.approx(old_row["paired_gain"], abs=1e-14)
        assert equal_row["kg"] == pytest.approx(old_row["kg"], abs=1e-14)
    assert equal_weight["actions"][0]["paired_gain_standard_error"] is None
    assert weighted["fantasy_weights"] == weights.tolist()
    for unweighted_row, row in zip(old["actions"], weighted["actions"]):
        assert row["fantasy_objective_observations"] == (
            unweighted_row["fantasy_objective_observations"])
        assert row["selected_indices"] == unweighted_row["selected_indices"]
        gains = (np.asarray(row["posterior_utilities"])
                 - np.asarray(row["incumbent_posterior_utilities"]))
        assert row["paired_gain"] == pytest.approx(weights @ gains)
        assert row["kg"] == pytest.approx(
            weights @ row["posterior_utilities"] - weighted["baseline_utility"])
        assert row["paired_gain_standard_error"] is None
        assert row["kg_standard_error"] is None
        row["type"] = "new" if row["action_index"] else "repeat"
        unweighted_row["type"] = row["type"]
    for row in equal_weight["actions"]:
        row["type"] = "new" if row["action_index"] else "repeat"
    augmented = augment_continuous_with_incumbent(weighted)
    equal_augmented = augment_continuous_with_incumbent(equal_weight)
    old_augmented = augment_continuous_with_incumbent(old)
    for row in augmented["actions"]:
        gains = (np.asarray(row["posterior_utilities"])
                 - np.asarray(row["incumbent_posterior_utilities"]))
        assert row["paired_gain"] == pytest.approx(weights @ gains)
        assert row["paired_gain_standard_error"] is None
    result = evaluate_continuous_sets(
        **parameters, saved=augmented, rng=None, sigma=1., n_paths=16,
        evaluation_draws=e, fantasy_weights=weights,
        return_path_gains=True, **settings)
    assert result["fantasy_weights"] == weights.tolist()
    assert "conditional on this weighted fantasy batch" in (
        result["standard_error_scope"])
    old_evaluation = evaluate_continuous_sets(
        **parameters, saved=old_augmented, rng=None, sigma=1., n_paths=16,
        evaluation_draws=e, return_path_gains=True, **settings)
    equal_evaluation = evaluate_continuous_sets(
        **parameters, saved=equal_augmented, rng=None, sigma=1., n_paths=16,
        evaluation_draws=e, return_path_gains=True, **settings)
    for index in (1, 0):
        np.testing.assert_allclose(
            old_evaluation["paired_paths_by_action"][index],
            equal_evaluation["paired_paths_by_action"][index],
            rtol=0., atol=1e-14)
    expected = {int(i): np.zeros(16) for i in parameters["action_indices"]}
    for j in range(4):
        single = evaluate_continuous_sets(
            **parameters, saved=_single_fantasy(augmented, j), rng=None,
            sigma=1., n_paths=16, evaluation_draws=e,
            return_path_gains=True, **settings)
        for index in expected:
            expected[index] += weights[j]*single["paired_paths_by_action"][index]
    for index, path in expected.items():
        np.testing.assert_allclose(
            result["paired_paths_by_action"][index], path,
            rtol=0., atol=1e-14)
    with pytest.raises(ValueError, match="differ from saved"):
        evaluate_continuous_sets(
            **parameters, saved=augmented, rng=None, sigma=1., n_paths=16,
            evaluation_draws=e, fantasy_weights=weights[::-1], **settings)


def test_runner_retains_weights_in_saved_selection_and_path_order(monkeypatch):
    parameters = _toy()
    state = {
        "parameters": parameters,
        "terminal": {"max_selected": 1, "n_validation": 512,
                     "alpha": .05, "delta": .05},
        "labels": {1: "new", 0: "repeat"},
        "sigma": 1., "pool": [[0], [1]],
        "observed_designs": {(0,)},
        "proposal": SimpleNamespace(
            pool_designs=[(0,), (1,)], selected_design=(0,)),
    }
    monkeypatch.setattr(diagnostic, "SELECTION_PATHS", 8)
    monkeypatch.setattr(diagnostic, "FANTASIES", 4)
    monkeypatch.setattr(diagnostic, "EVALUATION_PATHS", 16)
    weights = np.asarray([.7, .1, .1, .1])
    draws = {
        "S0": prior._selection_draws(parameters, "B", "S0", n_paths=8),
        "F4": {**prior._fantasy_draws("B", "F0", n_fantasies=4),
               "fantasy_weights": weights,
               "stratum_by_fantasy": np.asarray([0, 0, 1, 1])},
        "E0": prior._evaluation_draws(parameters, "B", "E0", n_paths=16),
    }
    summary, paths = diagnostic.score_cell(state, "S0", "F4", "E0", draws)
    assert summary["selection"]["fantasy_weights"] == weights.tolist()
    assert summary["fantasy_weights"] == weights.tolist()
    assert summary["action_indices_in_path_file_order"] == [1, 0]
    assert paths.shape == (2, 16)
    assert all(row["paired_gain_standard_error"] is not None
               for row in summary["independent_action_scores"])
