from types import SimpleNamespace

import numpy as np
import pytest

from research_v4 import analyze_tan_tail_shape_quantile as analysis


def _predictions():
    return {
        "event_probit": .2, "continuous_g_gaussian": .2,
        "continuous_g_heteroscedastic": .2, "tail_event_probability": .2,
        "event_probit_posterior_feasibility": .6,
        "continuous_g_posterior_feasibility": .6,
        "heteroscedastic_posterior_feasibility": .6,
        "g1_quantile_95": -.1, "tail_quantile_95": -.1,
        "direct_quantile_95": -.1,
    }


def test_first_visit_uses_strict_prefix_and_fixed_tail_residual_rule(monkeypatch):
    class Domain:
        def normalize(self, design):
            return np.asarray(design, dtype=float) / 200

    rows = [((i, 0, 0, 0, 0), -1., 0) for i in range(128)]
    rows += [((200, 0, 0, 0, 0), 1., 1),
             ((200, 0, 0, 0, 0), 2., 1),
             ((201, 0, 0, 0, 0), -2., 0)]
    benchmark = SimpleNamespace(domain=Domain())
    monkeypatch.setattr(analysis, "_read_arm", lambda source, **kwargs: (
        benchmark, {"problem": "RZDT1", "source_seed": 1,
                    "regime": analysis.REGIME}, rows))
    monkeypatch.setattr(analysis, "fit_risk", lambda *args, **kwargs: SimpleNamespace(
        diagnostics={"selected_feature_amplitude": 1.}))
    monkeypatch.setattr(analysis, "initial_oof_standardized_residuals",
                        lambda *args: np.zeros(128))
    prefix_lengths = []
    tail_counts = []
    direct_lengths = []

    def fake_predict(history, index, design, amplitude, domain):
        assert len(history[:index]) == index
        prefix_lengths.append(index)
        return {"event_probit": .2, "continuous_g_gaussian": .3}

    def fake_g1(history, index, design, domain):
        assert index == prefix_lengths[-1]
        return {"continuous_g_heteroscedastic": .4,
                "heteroscedastic_mean": 0.,
                "heteroscedastic_noise_scale": 1.}

    def fake_tail(mean, scale, residuals):
        tail_counts.append(len(residuals))
        return {"quantile_95": -.1, "event_probability": .05,
                "residual_count": len(residuals)}

    def fake_direct(x, designs, g, *, penalty):
        direct_lengths.append(len(g))
        assert len(x) == len(designs) == len(g)
        assert penalty == .001
        return SimpleNamespace(
            diagnostics={"training_responses": len(g)},
            predict=lambda query: {"quantile_95": np.array([-.1])})

    monkeypatch.setattr(analysis, "_predict", fake_predict)
    monkeypatch.setattr(analysis, "_predict_heteroscedastic", fake_g1)
    monkeypatch.setattr(analysis, "tail_predict", fake_tail)
    monkeypatch.setattr(analysis, "fit_direct_g_quantile_95", fake_direct)
    _, arm = analysis._predict_arm("mock")
    assert prefix_lengths == direct_lengths == [128, 130]
    assert tail_counts == [128, 129]
    assert [row["call"] for row in arm["predictions"]] == [129, 131]
    assert all("true_quantile_95" not in row for row in arm["predictions"])


@pytest.mark.parametrize("standardized", [False, True])
def test_all_arms_are_predicted_before_analytic_truth_is_read(monkeypatch,
                                                               standardized):
    predicted = []
    expected_mode = standardized

    class Benchmark:
        def violation_probability(self, design):
            assert len(predicted) == 2
            return .2 if design[0] else .03

        def chance_margin(self, design):
            assert len(predicted) == 2
            return .1 if design[0] else -.1

    def fake_predict_arm(source, *, standardized):
        assert standardized == expected_mode
        predicted.append(source)
        index = len(predicted)
        return Benchmark(), {
            "problem": "RZDT1" if index == 1 else "RZDT2", "seed": index,
            "source_physical_responses": 257,
            "predictions": [{"design": [index - 1], "event": 0, "g": -1.,
                             "predictions": _predictions()}],
        }

    monkeypatch.setattr(analysis, "_predict_arm", fake_predict_arm)
    result = analysis.analyze_panel(["first", "second"], standardized=standardized)
    assert predicted == ["first", "second"]
    assert result["source_physical_responses"] == 514
    assert result["summary"]["all"]["first_visits"] == 2
    assert result["summary"]["RZDT1"]["true_safe"] == 1
    assert result["summary"]["RZDT2"]["true_unsafe"] == 1
    assert result["interpretation_limit"] == (
        analysis.STANDARDIZED_INTERPRETATION_LIMIT if standardized
        else analysis.INTERPRETATION_LIMIT)


def test_quantile_and_event_scores_keep_direct_model_probability_free():
    records = [
        {"event": 1, "g": 1., "true_chance_feasible": False,
         "true_violation_probability": .2, "true_quantile_95": .5,
         "predictions": _predictions()},
        {"event": 0, "g": -1., "true_chance_feasible": True,
         "true_violation_probability": .03, "true_quantile_95": -.5,
         "predictions": {**_predictions(), "direct_quantile_95": .1}},
    ]
    summary = analysis._summarize(records)
    assert summary["first_visits"] == 2
    assert summary["models"]["direct"]["false_safe"] == 1
    assert summary["models"]["direct"]["severe_false_safe"] == 1
    assert summary["models"]["direct"]["true_safe_covered"] == 0
    assert summary["models"]["direct"]["quantile_95_mae"] == pytest.approx(.6)
    assert summary["models"]["direct"]["pinball_95"] == pytest.approx(.55)
    assert "event_log_loss" not in summary["models"]["direct"]
    assert all("event_log_loss" in summary["models"][key]
               for key in ("B", "G0", "G1", "tail"))
