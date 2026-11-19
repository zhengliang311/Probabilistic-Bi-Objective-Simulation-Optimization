"""Scoring distinguishes physical retention, feasibility and objective error."""

from uuid import uuid4

import numpy as np
import pytest

from research_v4 import analyze_tan_v421_comparison as subject
from research_v4.validate_tan_v421_comparison import ROOT


def test_truth_is_not_opened_before_validation_completion(monkeypatch):
    path = ROOT / "outputs" / "test_fixtures" / f"v421_analysis_{uuid4().hex}"
    path.mkdir(parents=True)
    monkeypatch.setattr(subject, "_search_inputs", lambda _path: [])
    def forbidden(*_args, **_kwargs):
        raise AssertionError("analytic truth opened before completed validation")
    monkeypatch.setattr(subject, "TanStressBenchmark", forbidden)
    with pytest.raises(FileNotFoundError):
        subject.analyze(path)


def test_returned_hypervolume_excludes_accepted_infeasible_points_and_scores_means():
    class Evaluator:
        def violation_probability(self, design):
            return .01 if design[0] == 0 else .2
        def mean_response(self, design):
            return (1., 1., -1.) if design[0] == 0 else (0., 0., 1.)
    result = {
        "accepted_designs": [[0], [1]], "physical_completed_calls": 1024,
        "points": [{"design": [0], "mean_response": [1.1, .8, -1.], "accepted": True},
                   {"design": [1], "mean_response": [.1, -.2, 1.], "accepted": True}]}
    scored = subject._validation_score(result, Evaluator(), (2., 2.), 1.)
    assert scored["returned_count"] == 2
    assert scored["returned_true_feasible_count"] == 1
    assert scored["returned_true_infeasible_count"] == 1
    assert scored["returned_severely_infeasible_count"] == 1
    assert scored["actual_returned_true_feasible_hv_ratio"] == 1.
    np.testing.assert_allclose(scored["returned_objective_mean_mae"], [.1, .2])
