"""Focused checks for the post-response terminal selection diagnostic."""

from itertools import combinations
from pathlib import Path

import pytest

from research_v4.diagnose_tan_initial_allocation_terminal import (
    _oracle_k_hv, _score_selection, score_all,
)
from research_v4.terminal import hypervolume_2d


def test_true_known_k_point_upper_bound_matches_enumeration():
    points = [(0.15, 0.9), (0.35, 0.52), (0.6, 0.25),
              (0.7, 0.8), (0.35, 0.52)]
    reference = (1., 1.)
    for k in (1, 2, 3):
        exact = max(hypervolume_2d(group, reference)
                    for size in range(1, k + 1)
                    for group in combinations(points, size))
        assert _oracle_k_hv(points, reference, k) == pytest.approx(exact)


def test_selected_true_safe_area_is_bounded_by_archive_oracle():
    class Truth:
        def mean_response(self, point):
            return {0: (.1, .8, 0.), 1: (.5, .3, 0.),
                    2: (.2, .2, 0.)}[point[0]]

        def violation_probability(self, point):
            return .2 if point[0] == 2 else .01

    selection = {"archive_designs": [[0], [1], [2]],
                 "selected_designs": [[0], [2]]}
    truth = Truth()
    reference = (1., 1.)
    bound = hypervolume_2d([truth.mean_response((0,))[:2],
                            truth.mean_response((1,))[:2]], reference)
    result = _score_selection(selection, truth, reference, bound)
    assert result["selected_true_feasible"] == 1
    assert result["selected_true_infeasible"] == 1
    assert result["selected_true_feasible_hv_ratio"] < 1.
    assert result["evaluated_oracle_k8_hv_ratio"] == pytest.approx(1.)
    assert result["gap_to_evaluated_oracle_k8_ratio"] > 0.


def test_missing_model_selection_prevents_analytic_truth(monkeypatch):
    monkeypatch.setattr(
        "research_v4.diagnose_tan_initial_allocation_terminal._preflight",
        lambda _: ({}, [{"problem": "RZDT1", "geometry_seed": 2026100413,
                         "arms": {"A": {}}}]))
    monkeypatch.setattr(
        "research_v4.diagnose_tan_initial_allocation_terminal.TanStressBenchmark",
        lambda *_: (_ for _ in ()).throw(AssertionError("truth read too early")))
    missing = Path(__file__).parent / "__no_such_terminal_study__"
    with pytest.raises(FileNotFoundError):
        score_all(missing, missing)
