import numpy as np

from research_v4 import conditional_knowledge_gradient as kg
from research_v4.terminal import greedy_terminal_selection_active
from research_v4.incumbent_policy import augment_with_incumbent


def test_explicit_set_utility_is_invariant_to_saved_index_order():
    points = np.array([[[.2, .7], [.5, .3], [.2, .7]], [[.3, .6], [.6, .2], [.3, .6]]])
    risks = np.array([[.04, .03, .02], [.01, .04, .03]])
    left = kg.explicit_set_utility(points, risks, [2, 0, 1], [1, 1], 13, 512, .05)
    right = kg.explicit_set_utility(points, risks, [0, 1, 2], [1, 1], 13, 512, .05)
    assert left == right


def test_equal_greedy_and_incumbent_sets_reuse_one_utility(monkeypatch):
    original, calls = kg.explicit_set_utility, []

    def count_calls(*args):
        calls.append(1)
        return original(*args)

    monkeypatch.setattr(kg, "explicit_set_utility", count_calls)
    answer = kg.conditional_path_kg(
        np.array([[.2, .3], [2., 2.]]), np.zeros((2, 2, 2)), np.ones((2, 2)),
        np.full(2, -100.), np.zeros((2, 2)), [0], [1, 1], np.random.default_rng(17),
        n_paths=4, n_fantasies=3, set_scoring="explicit")
    assert len(calls) == 1  # Baseline only; equal branch sets reuse A0.
    assert answer["actions"][0]["decision_gains"] == [0., 0., 0.]


def test_explicit_full_and_active_selection_preserve_branch_decisions():
    means = np.array([[2., .1], [.2, .7], [.5, .3], [.1, 2.], [.4, .6]])
    covariance = np.eye(5)*.001
    answers = []
    for selector in (None, greedy_terminal_selection_active):
        answer = kg.conditional_path_kg(
            means, np.stack((covariance, covariance)), np.full((5, 2), .1),
            np.full(5, -3.), np.eye(5)*.02, [1, 2], [1, 1], np.random.default_rng(25),
            fantasy_rng=np.random.default_rng(31), n_paths=8, n_fantasies=3,
            set_scoring="explicit", terminal_selector=selector)
        answers.append(augment_with_incumbent(answer))
    assert answers[0]["baseline_indices"] == answers[1]["baseline_indices"]
    for left, right in zip(answers[0]["actions"], answers[1]["actions"]):
        for field in ("branch_greedy_indices", "branch_selected_indices", "branch_used_incumbent",
                      "branch_greedy_utilities", "incumbent_branch_utilities", "paired_gain"):
            assert left[field] == right[field]


def test_active_selector_preserves_zero_mass_and_dominated_retention_semantics():
    points = np.array([[[0., 0.], [.1, .1], [.2, .2]], [[1., 0.], [.1, .1], [.2, .2]]])
    answer = greedy_terminal_selection_active(points, np.full((2, 3), .04), [1, 1],
                                       particle_weights=[0., 1.])
    np.testing.assert_array_equal(answer.indices, [1, 2])
    assert answer.cutoff == 13
    assert answer.utility_trajectory[-1] > answer.utility_trajectory[1]
