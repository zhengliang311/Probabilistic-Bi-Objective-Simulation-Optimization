"""Scoring, prospective splits, and retrospective grouping checks."""

import numpy as np

from research_v4 import diagnose_risk_generalization as diagnostic
from research_v4.diagnose_risk_generalization import _scores, _split
from research_v4.discrete import DiscreteDomain


def _rows():
    rows = [((0,), (0., 0.), 0) for _ in range(257)]
    for index, design in ((128, 1), (129, 1), (131, 2),
                          (192, 3), (193, 3), (194, 1), (195, 4)):
        rows[index] = ((design,), (0., 0.), index % 2)
    return rows


def test_prospective_windows_score_only_first_visits_without_future_training():
    rows = _rows()
    train, test = _split(rows, "prospective_128", random_seed=0)
    assert train == list(range(128))
    assert test == [128, 131]
    assert {rows[i][0] for i in train}.isdisjoint({rows[i][0] for i in test})
    train, test = _split(rows, "prospective_192", random_seed=0)
    assert train == list(range(192))
    assert test == [192, 195]
    assert {rows[i][0] for i in train}.isdisjoint({rows[i][0] for i in test})


def test_grouped_split_holds_out_every_replicate_of_a_design():
    rows = [((i,), (0., 0.), 0) for i in range(10) for _ in range(i + 1)]
    train, test = _split(rows, "grouped", random_seed=7)
    assert len({rows[i][0] for i in test}) == 2
    assert {rows[i][0] for i in train}.isdisjoint({rows[i][0] for i in test})
    assert len(train) + len(test) == len(rows)


def test_binomial_scores_use_each_event_once_and_keep_probability_binning():
    p = np.array([.2, .8])
    counts = np.array([2, 3])
    violations = np.array([1, 2])
    result = _scores(p, counts, violations)
    direct_log_loss = -(np.log(.2) + np.log(.8)
                        + 2*np.log(.8) + np.log(.2)) / 5
    direct_brier = ((1-.2)**2 + .2**2 + 2*(1-.8)**2 + .8**2) / 5
    assert result["responses"] == 5
    assert result["violations"] == 3
    assert np.isclose(result["log_loss"], direct_log_loss)
    assert np.isclose(result["brier"], direct_brier)
    assert sum(row["responses"] for row in result["calibration"]) == 5
    assert np.isclose(sum(row["predicted_violations"] for row in result["calibration"]),
                      result["predicted_violations"])
    parts = [{"models": {"feature": {"scores": _scores([p[i]],
                                                        [counts[i]], [violations[i]])}}}
             for i in range(2)]
    pooled = diagnostic._pooled_results(parts, "feature")
    assert np.isclose(pooled["log_loss"], result["log_loss"])
    assert sum(row["responses"] for row in pooled["calibration"]) == 5


def test_prequential_models_see_only_responses_before_first_visit(monkeypatch):
    calls = []

    class Model:
        diagnostics = {"selected_feature_amplitude": 10., "selected_lengthscale": .5}

        def predict(self, x):
            return {"probability": np.full(len(x), .1),
                    "latent_variance": np.full(len(x), .25)}

    def fake_fit(x, counts, violations, residual):
        calls.append((int(counts.sum()), int(violations.sum()), residual))
        return Model()

    monkeypatch.setattr(diagnostic, "fit_risk", fake_fit)
    result = diagnostic._evaluate_prequential(DiscreteDomain((tuple(range(5)),)), _rows())
    assert [x[0] for x in calls] == [128, 128, 131, 131, 192, 192, 195, 195]
    assert [x[1] for x in calls] == [0, 0, 1, 1, 2, 2, 3, 3]
    assert result["heldout_responses"] == 4
    assert result["models"]["feature"]["scores"]["violations"] == 2
