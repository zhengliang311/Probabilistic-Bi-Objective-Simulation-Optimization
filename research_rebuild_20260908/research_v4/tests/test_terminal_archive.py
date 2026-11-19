from copy import deepcopy

import numpy as np
import pytest

from research_v4.candidates import CandidateProposal, _retain_archive
from research_v4.discrete import DiscreteDomain
from research_v4.terminal_archive import replace_terminal_archive


class LookupModel:
    def __init__(self, values, maximum, key):
        self.values = np.asarray(values)
        self.maximum = maximum
        self.key = key
        self.calls = []

    def predict(self, x):
        self.calls.append(x.copy())
        return {self.key: self.values[np.rint(x[:, 0]*self.maximum).astype(int)]}


def make_case(predicted_means, predicted_risks, cap):
    n = len(predicted_means)
    domain = DiscreteDomain((range(n+3),))
    archive = tuple((i,) for i in range(n))
    observed_means = np.column_stack((np.arange(n), np.arange(n)))
    observed_risks = np.zeros(n)
    first = np.linspace(.05, .95, 9)
    retained = _retain_archive(observed_means, observed_risks,
                               np.column_stack((first, 1.-first)), np.zeros(2),
                               np.full(2, n-1), .05, cap)
    pool = tuple(archive[i] for i in retained) + ((n+1,), (n,))
    diagnostics = {"archive_retained": cap, "archive_observed": n, "pool_size": len(pool),
                   "selected_pool_index": cap, "selected_weight_index": 0,
                   "selected_origin": [0., 0.], "posterior_path_origins": [[0., 0.]],
                   "distinct_path_weight_winners": 1, "candidates_below_observed_origin": [0],
                   "posterior_prediction_points": 3*len(pool)}
    proposal = CandidateProposal(pool, np.asarray([domain.normalize(p) for p in pool]),
                                 np.arange(cap, len(pool)), pool[cap], diagnostics)
    objective_models = [LookupModel(np.asarray(predicted_means)[:, j], n+2, "mean") for j in range(2)]
    risk_model = LookupModel(predicted_risks, n+2, "probability")
    return (proposal, domain, archive, observed_means, observed_risks, objective_models, risk_model)


def test_risk_filter_precedes_dominance_and_keeps_observed_representative():
    args = make_case([[5., 5.], [-1., -1.], [0., 1.], [1., 0.], [2., 2.]],
                     [.01, .5, .01, .05, .01], 3)
    result = replace_terminal_archive(*args, alpha=.05, archive_cap=3)
    assert result.pool_designs[:3] == ((0,), (2,), (3,))
    assert (1,) not in result.pool_designs  # Unsafe dominator cannot remove the safe front.
    assert result.diagnostics["front_count"] == 2
    assert result.diagnostics["front_retained"] == 2
    assert result.diagnostics["archive_replaced"] == 2


@pytest.mark.parametrize("means,cap,expected,front_count", [
    # The protected observed representative is dominated in posterior mean;
    # two remaining slots preserve the front extremes by crowding distance.
    ([[9., 9.], [0., 4.], [1., 3.], [2., 2.], [3., 1.], [4., 0.]],
     3, ((0,), (1,), (5,)), 5),
    # With a short front, spare capacity uses original chronological spacing.
    ([[9., 9.], [2., 2.], [0., 0.], [3., 3.], [4., 4.], [5., 5.], [6., 6.]],
     5, ((0,), (2,), (1,), (4,), (6,)), 1),
    # Duplicate objective vectors and constant coordinates must not create
    # undefined distances; exact ties retain chronological design order.
    ([[9., 9.], [0., 0.], [0., 0.], [0., 0.], [0., 0.]],
     3, ((0,), (1,), (2,)), 4),
])
def test_crowding_capacity_chronological_fill_and_duplicates(means, cap, expected, front_count):
    args = make_case(means, np.full(len(means), .01), cap)
    result = replace_terminal_archive(*args, alpha=.05, archive_cap=cap)
    assert result.pool_designs[:cap] == expected
    assert result.diagnostics["front_count"] == front_count
    assert result.diagnostics["archive_retained"] == cap


def test_replacement_preserves_fresh_candidates_inputs_and_only_predicts_learning_designs():
    args = make_case([[9., 9.], [3., 3.], [0., 1.], [1., 0.], [2., 2.]],
                     np.full(5, .01), 3)
    proposal, domain, archive, means, risks, objectives, risk_model = args
    original = deepcopy(proposal)
    original_means, original_risks = means.copy(), risks.copy()
    result = replace_terminal_archive(*args, alpha=.05, archive_cap=3)
    assert result is not proposal
    assert result.pool_designs[3:] == original.pool_designs[3:] == ((6,), (5,))
    np.testing.assert_array_equal(result.new_indices, original.new_indices)
    np.testing.assert_array_equal(result.normalized,
                                  [domain.normalize(point) for point in result.pool_designs])
    assert len(result.pool_designs) == len(set(result.pool_designs)) == len(original.pool_designs)
    assert result.selected_design is None
    assert not any(field.startswith("selected_") for field in result.diagnostics)
    assert "posterior_path_origins" not in result.diagnostics
    assert "distinct_path_weight_winners" not in result.diagnostics
    assert result.diagnostics["terminal_archive_rule"] == "predicted_front"
    assert result.diagnostics["terminal_archive_prediction_points"] == 3*len(archive)
    for model in [*objectives, risk_model]:
        assert len(model.calls) == 1
        np.testing.assert_array_equal(model.calls[0], [domain.normalize(point) for point in archive])
    assert proposal.pool_designs == original.pool_designs
    assert proposal.selected_design == original.selected_design
    assert proposal.diagnostics == original.diagnostics
    np.testing.assert_array_equal(proposal.normalized, original.normalized)
    np.testing.assert_array_equal(proposal.new_indices, original.new_indices)
    np.testing.assert_array_equal(means, original_means)
    np.testing.assert_array_equal(risks, original_risks)
