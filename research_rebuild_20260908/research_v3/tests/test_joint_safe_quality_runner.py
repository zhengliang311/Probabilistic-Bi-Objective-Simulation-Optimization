import numpy as np

from research_v3.run_joint_safe_quality_selection import candidate_family, choose_candidate


def test_candidate_family_keeps_all_distinct_saved_sets_including_empty():
    trace = [{'optimizer_keys': keys} for keys in ([3, 1], [], [1, 3], [7])]
    assert candidate_family(trace) == [(), (1, 3), (7,)]


def test_choice_maximizes_success_count_then_uses_key_tuple():
    portfolios = [(9,), (2, 3), (1,)]
    success = np.array([[True, True, False], [True, True, True], [False, False, False]])
    assert choose_candidate(portfolios, success) == 1
