from copy import deepcopy

import numpy as np
import pytest

from research_v4.incumbent_policy import augment_with_incumbent


def test_selection_comparison_changes_actual_sets_preserves_greedy_and_retains_negative_kg():
    original = {
        "baseline_indices": [1, 2], "baseline_utility": 4.,
        "actions": [{
            "action_index": 7, "branch_probabilities": [.8, .2],
            "branch_selected_indices": [[[3], [4]], [[3], [2, 1]], [[3], [4]]],
            "branch_utilities": [[1., 2.], [1.3, 1.], [1.1, 2.]],
            "incumbent_branch_utilities": [[1.2, 1.5], [1.3, 1.+1e-10], [1.2, 3.]],
        }],
    }
    snapshot = deepcopy(original)
    result = augment_with_incumbent(original)
    row = result["actions"][0]
    assert original == snapshot
    assert row["branch_greedy_indices"] == snapshot["actions"][0]["branch_selected_indices"]
    assert row["branch_greedy_utilities"] == snapshot["actions"][0]["branch_utilities"]
    assert row["branch_selected_indices"] == [[[1, 2], [4]], [[3], [2, 1]], [[1, 2], [1, 2]]]
    assert row["branch_used_incumbent"] == [[True, False], [False, False], [True, True]]
    np.testing.assert_allclose(row["posterior_utilities"], [1.36, 1.24, 1.56])
    assert row["incumbent_replacements"] == result["incumbent_replacements"] == 3
    assert row["incumbent_comparisons"] == result["incumbent_comparisons"] == 6
    assert row["kg"] == pytest.approx(np.mean([1.36, 1.24, 1.56])-4.)
    assert row["kg"] < 0
    assert row["decision_gains"][1] < 0  # Same-set arithmetic is retained, not clamped.
    assert row["paired_gain"] == pytest.approx(np.mean(row["decision_gains"]))
    assert row["kg_standard_error"] == pytest.approx(np.std([1.36, 1.24, 1.56], ddof=1)/np.sqrt(3))
    row["branch_selected_indices"][0][0].append(99)
    assert original == snapshot
    assert row["branch_greedy_indices"][0][0] == [3]


def test_zero_mass_branch_is_not_compared_and_ties_keep_greedy_set():
    original = {
        "baseline_indices": [1], "baseline_utility": 2.,
        "actions": [{
            "action_index": 3, "branch_probabilities": [1., 0.],
            "branch_selected_indices": [[[4], None]], "branch_utilities": [[.5, None]],
            "incumbent_branch_utilities": [[.5, None]],
        }],
    }
    result = augment_with_incumbent(original)
    row = result["actions"][0]
    assert row["branch_selected_indices"] == [[[4], None]]
    assert row["branch_used_incumbent"] == [[False, False]]
    assert result["incumbent_replacements"] == 0
    assert result["incumbent_comparisons"] == 1
    assert row["kg"] == -1.5
    assert row["kg_standard_error"] is None
