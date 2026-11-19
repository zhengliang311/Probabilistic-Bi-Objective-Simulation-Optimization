"""Focused contracts for the frozen-path, zero-response gap analysis."""

import numpy as np
import pytest

from research_v4 import diagnose_tan_v418_gaps as gaps
from research_v4 import diagnose_tan_v418_candidate_models as candidate_models


class _ToyTruth:
    values = {(0,): (.6, .6), (1,): (.2, .9), (2,): (.1, .8)}
    domain = object()

    def mean_response(self, point):
        return (*self.values[tuple(point)], -.1)

    def violation_probability(self, point):
        return 0.


def test_incomplete_six_block_preflight_precedes_benchmark_truth(monkeypatch):
    def incomplete(_root):
        raise ValueError("incomplete ledger")

    def forbidden(*_args):
        raise AssertionError("truth queried before preflight")

    monkeypatch.setattr(gaps, "_preflight", incomplete)
    monkeypatch.setattr(gaps, "TanStressBenchmark", forbidden)
    with pytest.raises(ValueError, match="incomplete ledger"):
        gaps.analyze("unused")


def test_candidate_reachability_keeps_repeat_information_value_separate():
    decision = {
        "calls_before": 128,
        "candidate_pool": [[0], [1], [2]],
        "selected_pool_index": 0,
        "selected_design": [0], "selected_type": "repeat",
        "acquisition": {"fallback_triggered": False},
        "independent_action_scores": [
            {"action_index": 1, "design": [1], "type": "new",
             "paired_gain": .1, "paired_gain_standard_error": .01},
            {"action_index": 0, "design": [0], "type": "repeat",
             "paired_gain": .2, "paired_gain_standard_error": .02},
        ],
    }
    row = gaps._candidate_state(decision, [(0,)], _ToyTruth(), (1., 1.), 1.)
    assert row["best_new_in_full_pool"]["design"] == [2]
    assert row["best_new_in_scored_sixteen"]["design"] == [1]
    assert row["selected_kg_rank_among_scored_sixteen"] == 1
    assert row["selected_truth_known_immediate_new_design_increment"] is None
    assert row["top_three_saved_kg_scores"][0][
        "truth_known_immediate_new_design_increment"] is None
    assert row["best_new_in_full_pool"][
        "truth_known_immediate_expected_hv_ratio_increment"] > row[
            "best_new_in_scored_sixteen"][
                "truth_known_immediate_expected_hv_ratio_increment"]


def test_truth_greedy_does_not_exceed_eight_designs():
    truth = _ToyTruth()
    chosen = gaps._truth_greedy_eight([(0,), (1,), (2,)], truth, (1., 1.))
    assert 0 < len(chosen) <= gaps.K
    assert chosen[0] == (2,)


def test_candidate_model_comparison_deduplicates_and_checks_saved_refit(monkeypatch):
    decision = {
        "calls_before": 128,
        "candidate_pool": [[0], [1], [2]],
        "selected_pool_index": 0,
        "selected_design": [0], "selected_type": "repeat",
        "selected_predictive_violation_probability": .5,
        "acquisition": {"fallback_triggered": False},
        "independent_action_scores": [
            {"action_index": 1, "design": [1], "type": "new",
             "paired_gain": .1, "paired_gain_standard_error": .01},
            {"action_index": 0, "design": [0], "type": "repeat",
             "paired_gain": .2, "paired_gain_standard_error": .02},
        ],
    }
    rows = [{"call": call, "design": [0], "response": [.6, .6, -.1]}
            for call in range(1, 129)]

    def fitted(received_rows, _domain, designs):
        assert received_rows is rows
        assert designs == [(2,), (1,), (0,)]
        return (np.asarray([[.11, .81], [.21, .91], [.61, .61]]),
                np.asarray([.01, .02, .5]), np.asarray([.99, .98, .2]),
                np.asarray([.9, .8, .1]))

    monkeypatch.setattr(candidate_models, "_fit_terminal_predictions", fitted)
    state = candidate_models._candidate_model_state(
        decision, rows, _ToyTruth(), (1., 1.), 1.)
    points = state["unique_best_new_candidate_predictions"]
    assert [point["design"] for point in points] == [[2], [1]]
    assert points[0]["best_in_full_pool"]
    assert points[1]["best_in_scored_sixteen"]
    assert points[0]["working_Q_at_least_095"]
    assert state["selected_refit_predictive_violation_probability"] == .5
    decision["selected_predictive_violation_probability"] = .6
    with pytest.raises(ValueError, match="does not reproduce"):
        candidate_models._candidate_model_state(
            decision, rows, _ToyTruth(), (1., 1.), 1.)


def test_candidate_model_diagnostic_checks_ledger_before_truth(monkeypatch):
    def incomplete(_root):
        raise ValueError("incomplete ledger")

    def forbidden(*_args):
        raise AssertionError("truth queried before preflight")

    monkeypatch.setattr(candidate_models, "_preflight", incomplete)
    monkeypatch.setattr(candidate_models, "TanStressBenchmark", forbidden)
    with pytest.raises(ValueError, match="incomplete ledger"):
        candidate_models.analyze("unused")
