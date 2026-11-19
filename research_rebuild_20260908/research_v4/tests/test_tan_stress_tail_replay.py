"""Saved-response replay must make each tail prediction before its response."""

import json
from pathlib import Path

import numpy as np

from research_v4 import analyze_tan_stress_tail_replay as replay


def _record(call, g, truth):
    return {"call": call, "design": [call], "g": g, "event": int(g > 0),
            "true_violation_probability": truth,
            "true_chance_feasible": truth <= .05,
            "predictions": {"event_probit": .08, "continuous_g_gaussian": .07,
                            "continuous_g_heteroscedastic": .06,
                            "event_probit_posterior_feasibility": .2,
                            "continuous_g_posterior_feasibility": .3,
                            "heteroscedastic_posterior_feasibility": .4,
                            "heteroscedastic_mean": -.1,
                            "heteroscedastic_noise_scale": .05}}


def test_replay_uses_strict_previous_residuals_and_ignores_truth():
    first = _record(129, 1., .01)
    second = _record(130, -.2, .4)
    initial = np.linspace(-1, 1, 128)
    original = replay.replay_predictions([first, second], initial)
    first["true_violation_probability"] = .99
    first["true_chance_feasible"] = False
    second["true_violation_probability"] = .001
    second["true_chance_feasible"] = True
    changed_truth = replay.replay_predictions([first, second], initial)
    assert original == changed_truth
    assert [r["predictions"]["tail_residual_count"] for r in original] == [128, 129]
    assert original[0]["predictions"]["tail_quantile_95"] == changed_truth[0]["predictions"]["tail_quantile_95"]
    assert original[1]["predictions"]["tail_residual_quantile_95"] > original[0]["predictions"]["tail_residual_quantile_95"]


def test_arm_replay_never_calls_simulator_and_attaches_truth_after_prediction(monkeypatch):
    path = Path("saved.json")
    record = _record(129, -.2, .99)
    saved = json.dumps({"problem": "RZDT1", "seed": 1,
                        "regime": "heteroscedastic_gaussian", "source": "unused",
                        "first_visit_tests": 1, "predictions": [record]})
    monkeypatch.setattr(Path, "read_text", lambda self, **kwargs: saved)
    seen = []

    class Domain:
        def normalize(self, design):
            return (float(design[0]),)

    class Benchmark:
        domain = Domain()

        def make_simulator(self, *args):
            raise AssertionError("replay must not simulate")

        def violation_probability(self, design):
            assert seen == ["predicted"]
            return .02

        def _chance_margin(self, design):
            assert seen == ["predicted"]
            return -.04

    rows = [((0,), -.1, 0)] * 128 + [((129,), -.2, 0)]
    monkeypatch.setattr(replay, "_read_stress_arm", lambda source: (
        Benchmark(), {"problem": "RZDT1", "seed": 1,
                      "regime": "heteroscedastic_gaussian"}, rows))
    monkeypatch.setattr(replay, "initial_oof_standardized_residuals",
                        lambda *args: np.linspace(-1, 1, 128))
    original_predict = replay.tail_predict

    def predict(*args):
        answer = original_predict(*args)
        seen.append("predicted")
        return answer

    monkeypatch.setattr(replay, "tail_predict", predict)
    result = replay.analyze_arm(path)
    assert result["new_physical_responses"] == 0
    assert result["predictions"][0]["true_violation_probability"] == .02
    assert result["predictions"][0]["true_chance_feasible"] is True
    assert result["summary"]["models"]["tail"]["quantile_event_decision_disagreements"] >= 0
