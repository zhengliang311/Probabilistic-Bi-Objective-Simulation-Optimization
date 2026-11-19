"""The repeat response must influence later, but never current, risk forecasts."""

import numpy as np
import pytest
import json
from pathlib import Path

from research_v4.analyze_tan_tail_all_response_replay import _analyze_arm, replay_rows
from research_v4.constraint_tail_risk import tail_predict


def _saved(call, design, g, pool):
    tail = tail_predict(0., 1., pool)
    return {
        "call": call, "design": list(design), "g": g, "event": int(g > 0),
        "true_violation_probability": 0.,  # evaluator truth must not be read
        "predictions": {
            "heteroscedastic_mean": 0., "heteroscedastic_noise_scale": 1.,
            "tail_quantile_95": float(tail["quantile_95"]),
            "tail_event_probability": float(tail["event_probability"]),
            "tail_residual_count": int(tail["residual_count"]),
            "event_probit": .2, "continuous_g_gaussian": .3,
            "continuous_g_heteroscedastic": .4,
            "event_probit_posterior_feasibility": .8,
            "continuous_g_posterior_feasibility": .7,
            "heteroscedastic_posterior_feasibility": .6,
        },
    }


def _fixture(repeat_g=10., last_g=.1):
    a, b, c, d = (0,), (1,), (2,), (3,)
    rows = [(a, 0., 0), (b, 1., 1), (c, 0., 0),
            (a, repeat_g, int(repeat_g > 0)), (d, last_g, int(last_g > 0))]
    saved = [_saved(3, c, 0., np.array([0., 1.])),
             _saved(5, d, last_g, np.array([0., 1., 0.]))]
    return rows, saved


def test_repeat_updates_only_later_all_response_pool():
    rows, saved = _fixture()
    prefixes = []

    def predict_repeat(prefix, design):
        prefixes.append((tuple(prefix), design))
        return 0., 1.

    records, counts = replay_rows(
        rows, saved, np.array([0., 1.]), predict_repeat, initialization=2)
    assert [row["call"] for row in records] == [3, 5]
    assert len(prefixes) == 1 and len(prefixes[0][0]) == 3
    assert prefixes[0][1] == (0,)
    assert counts["first_visit_residuals_added"] == 2
    assert counts["repeat_residuals_added"] == 1
    assert counts["first_visit_pool_final_count"] == 4
    assert counts["all_response_pool_final_count"] == 5
    assert records[0]["first_visit_tail"] == records[0]["all_response_tail"]
    assert records[1]["all_response_tail"]["residual_quantile_95"] > 5
    assert records[1]["first_visit_tail"]["residual_quantile_95"] < 1


def test_future_responses_and_evaluator_truth_do_not_enter_current_prediction():
    initial = np.array([0., 1.])
    first_rows, first_saved = _fixture()
    changed_rows, changed_saved = _fixture(repeat_g=20., last_g=50.)
    first_saved[0]["true_violation_probability"] = .99
    changed_saved[0]["true_violation_probability"] = .01
    original, _ = replay_rows(
        first_rows, first_saved, initial, lambda prefix, design: (0., 1.),
        initialization=2)
    changed, _ = replay_rows(
        changed_rows, changed_saved, initial, lambda prefix, design: (0., 1.),
        initialization=2)
    assert original[0]["first_visit_tail"] == changed[0]["first_visit_tail"]
    assert original[0]["all_response_tail"] == changed[0]["all_response_tail"]
    assert original[1]["first_visit_tail"] == changed[1]["first_visit_tail"]
    assert original[1]["all_response_tail"] != changed[1]["all_response_tail"]


def test_saved_first_visit_rule_must_match_replayed_rule():
    rows, saved = _fixture()
    saved[1]["predictions"]["tail_quantile_95"] += .01
    with pytest.raises(ValueError, match="saved first-visit tail prediction changed"):
        replay_rows(rows, saved, np.array([0., 1.]),
                    lambda prefix, design: (0., 1.), initialization=2)


def test_existing_stress_arm_uses_upstream_first_visit_count(monkeypatch):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(root)
    panel = json.loads((root / "outputs/tan_stress_tail_fresh_20260928/tail_panel.json")
                       .read_text(encoding="utf-8"))
    saved = panel["arms"][0]
    assert "first_visit_tests" not in saved
    arm = _analyze_arm(saved, "stress")
    assert arm["summary"]["first_visits"] == len(saved["predictions"])
    assert arm["calibration"]["repeat_residuals_added"] > 0
