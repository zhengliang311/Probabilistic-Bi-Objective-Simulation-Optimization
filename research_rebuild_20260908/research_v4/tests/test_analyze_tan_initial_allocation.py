"""Targeted checks for the read-only fixed-allocation scorer."""

import pytest
from pathlib import Path

from research_v4.analyze_tan_initial_allocation import (
    _score_prediction_slices, analyze, status,
)


class _TwoDesignTruth:
    def mean_response(self, design):
        return (0.2, 0.2, -0.1) if design[0] == 0 else (0.3, 0.3, 0.1)

    def violation_probability(self, design):
        return .02 if design[0] == 0 else .20

    def noise_scale(self, design):
        return .1


def test_next_event_probability_and_posterior_q_are_distinct():
    cell = {
        "designs": [[0], [1]],
        "objective_mean": [[.2, .2], [.3, .3]],
        "b": {"next_event_violation_probability": [.01, .01],
              "posterior_chance_feasibility_probability": [.20, .99]},
        "g0": {"next_event_violation_probability": [.01, .01],
               "posterior_chance_feasibility_probability": [.20, .99],
               "conditional_q95": [.06448536269514722, .2644853626951472]},
    }
    prediction = {"reference": [1., 1.],
                  "sections": {name: cell for name in ("axis", "panel", "pool")}}
    score = _score_prediction_slices(prediction, _TwoDesignTruth())["panel"]
    assert score["missed_true_feasible_inside_reference"] == 0
    assert score["risk"]["G0"]["conditional_q95_mae"] == pytest.approx(0.)
    next_event = score["risk"]["G0"]["next_event_p_at_most_005"]
    posterior = score["risk"]["G0"]["posterior_Q_at_least_095"]
    assert (next_event["true_feasible_covered"], next_event["severe_false_accepted"]) == (1, 1)
    assert (posterior["true_feasible_covered"], posterior["severe_false_accepted"]) == (0, 1)

    # Marginal posterior coverage and objective classification can both show
    # support while their intersection retains no truly relevant design.
    cell["objective_mean"] = [[1.2, .2], [.3, .3]]
    cell["g0"]["posterior_chance_feasibility_probability"] = [.99, .99]
    score = _score_prediction_slices(prediction, _TwoDesignTruth())["panel"]
    assert score["risk"]["G0"]["posterior_Q_at_least_095"]["true_feasible_covered"] == 1
    joint = score["risk"]["G0"]["joint_objective_mean_and_posterior_Q"]
    assert (joint["true_relevant_covered"], joint["true_relevant_missed"],
            joint["severe_false_accepted"]) == (0, 1, 1)


def test_incomplete_study_never_enters_analytic_scoring(monkeypatch):
    def forbidden(_):
        raise AssertionError("analytic truth constructed before completion")

    monkeypatch.setattr(
        "research_v4.analyze_tan_initial_allocation.TanStressBenchmark", forbidden)
    missing = Path(__file__).parent / "__no_such_study__"
    assert status(missing)["analytic_truth_queries"] == 0
    with pytest.raises(FileNotFoundError):
        analyze(missing)
