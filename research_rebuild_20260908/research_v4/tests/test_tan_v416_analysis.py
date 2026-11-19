"""The saved-response scorer must preserve its evidence and risk denominators."""

import pytest
from pathlib import Path
from uuid import uuid4

from research_v4 import analyze_tan_mainline_short_horizon as analysis


class _Truth:
    p = {(0,): .01, (1,): .20, (2,): .04}

    def violation_probability(self, design):
        return self.p[tuple(design)]

    def mean_response(self, design):
        return (0., 0., 0.)

    def noise_scale(self, design):
        return .1


def _point(design, p_hat, Q):
    return {"design": [design], "visited": False,
            "G0": {"p_hat": p_hat, "Q": Q,
                   "mean_q95": analysis.Z95*.1},
            "Rstar": {"p_hat": .01, "Q": .99,
                      "mean_q95": analysis.Z95*.1 + .02}}


def test_risk_score_keeps_true_feasible_coverage_and_severe_false_acceptance():
    points = [_point(0, .01, .99), _point(1, .03, .98),
              _point(2, .08, .97)]
    result = analysis._risk_score(points, _Truth())
    assert result["designs"] == 3
    assert result["true_feasible"] == 2
    assert result["true_severely_unsafe"] == 1
    g0 = result["models"]["G0"]
    assert g0["p_hat_at_most_005"] == {
        "accepted": 2, "true_feasible_covered": 1,
        "false_accepted": 1, "severe_false_accepted": 1}
    assert g0["posterior_Q_at_least_095"]["true_feasible_covered"] == 2
    assert result["models"]["Rstar"]["conditional_q95_mae"] == pytest.approx(.02)


def test_incomplete_record_is_rejected_before_analytic_truth(monkeypatch):
    def forbidden(*args):
        raise AssertionError("analytic truth was queried before saved records")

    monkeypatch.setattr(analysis, "TanStressBenchmark", forbidden)
    missing = Path(__file__).resolve().parents[2] / "outputs" / uuid4().hex
    with pytest.raises(FileNotFoundError):
        analysis.analyze(missing)


def test_shadow_accepts_probability_roundoff_but_not_material_overflow():
    point = _point(0, .01, .99)
    point["Rstar"]["Q"] = 1.0000000000000002
    record = {"phase": "query", "arm": "sequential",
              "training_responses": 128, "selected_design": [0],
              "points": [point]}
    analysis._shadow(record, phase="query", arm="sequential", n_train=128,
                     expected_designs=[[0]], seen=set(), label="roundoff")
    point["Rstar"]["Q"] = 1.001
    with pytest.raises(ValueError, match="invalid Rstar risk prediction"):
        analysis._shadow(record, phase="query", arm="sequential", n_train=128,
                         expected_designs=[[0]], seen=set(), label="overflow")
