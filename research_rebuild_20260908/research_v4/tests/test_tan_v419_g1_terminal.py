"""Focused checks for the zero-response G1 terminal comparison."""

import json
import numpy as np

from research_v4 import tan_v419_g1_terminal as subject


def test_g1_standardization_uses_each_design_scale():
    mean, covariance = subject._standardized_g1_moments({
        "mean": np.array([1., 2.]),
        "covariance": np.array([[4., 2.], [2., 9.]]),
        "noise_variance": np.array([1., 4.])})
    np.testing.assert_allclose(mean, [1., 1.])
    np.testing.assert_allclose(covariance, [[4., 1.], [1., 2.25]])


def test_source_prefixes_match_all_frozen_checkpoints():
    inputs = subject._source_prefixes(subject.SOURCE)
    assert len(inputs) == 18
    assert {(problem, seed, checkpoint) for problem, seed, checkpoint, *_ in inputs} == {
        (problem, seed, checkpoint)
        for problem in subject.PROBLEMS for seed in subject.SEEDS
        for checkpoint in subject.CHECKPOINTS}
    assert all(len(rows) == checkpoint for _, _, checkpoint, _, _, rows in inputs)


def test_terminal_uses_heteroscedastic_raw_g_on_same_prefix(monkeypatch):
    problem, seed, checkpoint, domain, reference, rows = subject._source_prefixes(
        subject.SOURCE)[0]
    original = subject.fit_constraint_risk
    arguments = []

    def checked_fit(*args, **kwargs):
        arguments.append(kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(subject, "fit_constraint_risk", checked_fit)
    record = subject._recommend(rows, domain, reference, problem=problem,
                                seed=seed, checkpoint=checkpoint)
    assert arguments == [{"residual": False, "heteroscedastic": True}]
    assert record["response_prefix"] == rows
    assert record["selection_paths"] == 2048
    assert record["nominal_validation_replications"] == 512
    assert record["new_physical_calls"] == 0
    assert all(point in record["visited_designs"]
               for point in record["recommended_designs"])


def test_only_risk_fit_differs_from_saved_g0_rule(monkeypatch):
    problem, seed, checkpoint, domain, reference, rows = next(
        item for item in subject._source_prefixes(subject.SOURCE)
        if item[:3] == ("RZDT1", 2026100420, 192))
    original_fit = subject.fit_constraint_risk

    def g0_fit(*args, **kwargs):
        return original_fit(*args, **{**kwargs, "heteroscedastic": False})

    monkeypatch.setattr(subject, "fit_constraint_risk", g0_fit)
    reconstructed = subject._recommend(rows, domain, reference, problem=problem,
                                       seed=seed, checkpoint=checkpoint)
    saved_path = (subject.SOURCE / f"{problem}_{seed}" / "sequential" /
                  "recommendation_192.json")
    saved = json.loads(saved_path.read_text(encoding="utf-8"))
    assert reconstructed["recommended_indices"] == saved["recommended_indices"]
