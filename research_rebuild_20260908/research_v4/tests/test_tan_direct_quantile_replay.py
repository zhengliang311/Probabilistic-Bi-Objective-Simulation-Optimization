"""Temporal and scoring contracts for saved-response direct-q95 replay."""

import copy

import numpy as np

from research_v4 import analyze_tan_direct_quantile_replay as replay


class _Domain:
    def normalize(self, design):
        return tuple(float(value) for value in design)


def test_future_response_and_evaluator_truth_cannot_change_past_prediction(monkeypatch):
    rows = [((0, 0, 0, 0, 0), 0., 0)] * 128 + [
        ((1, 0, 0, 0, 0), 3., 1), ((2, 0, 0, 0, 0), 7., 1)]
    saved = [
        {"call": 129, "design": [1, 0, 0, 0, 0], "g": 3.,
         "true_quantile_95": -100., "true_violation_probability": .9},
        {"call": 130, "design": [2, 0, 0, 0, 0], "g": 7.,
         "true_quantile_95": 100., "true_violation_probability": .1},
    ]
    prefixes = []

    def fit_stub(x, designs, g, *, penalty):
        prefixes.append((len(g), float(g[-1])))

        class Model:
            diagnostics = {"training_responses": len(g),
                           "observed_above_fitted_quantile": 0}

            def predict(self, query):
                return {"quantile_95": np.full(len(query), g[-1])}

        return Model()

    monkeypatch.setattr(replay, "fit_direct_g_quantile_95", fit_stub)
    original = replay.replay_direct_predictions(saved, rows, _Domain())
    assert prefixes == [(128, 0.), (129, 3.)]
    assert [item["direct_quantile_95"] for item in original] == [0., 3.]

    altered_saved = copy.deepcopy(saved)
    altered_saved[0]["true_quantile_95"] = 100000.
    altered_saved[1]["true_violation_probability"] = 0.
    altered_rows = rows[:129] + [((2, 0, 0, 0, 0), -1000., 0)]
    assert replay.replay_direct_predictions(altered_saved, altered_rows, _Domain()) == original

    changed_prior = rows[:128] + [((1, 0, 0, 0, 0), -4., 0)] + rows[129:]
    changed = replay.replay_direct_predictions(saved, changed_prior, _Domain())
    assert changed[0]["direct_quantile_95"] == original[0]["direct_quantile_95"]
    assert changed[1]["direct_quantile_95"] == -4.


def test_direct_has_pinball_and_no_event_probability():
    predictions = {
        "event_probit_posterior_feasibility": .8,
        "continuous_g_posterior_feasibility": .8,
        "heteroscedastic_posterior_feasibility": .8,
        "g1_quantile_95": -.2,
        "tail_quantile_95": -.1,
        "direct_quantile_95": .2,
    }
    records = [{"g": 1., "true_chance_feasible": False,
                "true_violation_probability": .2, "true_quantile_95": .1,
                "predictions": predictions}]
    summary = replay._summarize(records)["models"]
    assert summary["direct"]["predicted_safe"] == 0
    assert summary["direct"]["quantile_95_mae"] == .1
    assert np.isclose(summary["direct"]["pinball_95_loss"], .76)
    assert summary["G1"]["false_safe"] == 1
    assert summary["B"]["quantile_95_mae"] is None
    assert summary["G0"]["pinball_95_loss"] is None
