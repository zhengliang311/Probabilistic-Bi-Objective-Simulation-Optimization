"""Checkpoint recommendation contracts for the fresh sequential experiment."""

import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import tan_v418_terminal as terminal
from research_v4 import adaptive_b_g0_step as step
from research_v4.tan_benchmarks import TanBenchmark
from research_v4.tan_stress_benchmarks import TanStressBenchmark


@pytest.fixture
def test_root():
    output = Path(__file__).resolve().parents[2] / "outputs"
    path = output / f"_v418_terminal_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        if output.resolve() not in path.resolve().parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(path)


def _responses():
    domain = TanBenchmark("RZDT1").domain
    rng = np.random.default_rng(418)
    designs = []
    while len(designs) < 16:
        design = domain.sample(rng)
        if design not in designs:
            designs.append(design)
    rows = []
    for call in range(1, 193):
        design = designs[(call - 1) // 8] if call <= 128 else designs[(call - 129) % 16]
        x = domain.normalize(design)
        rows.append({"call": call, "design": list(design),
                     "response": [float(x[0] + .06*rng.normal()),
                                  float(2. - x[0] + .2*sum(x[1:]) + .06*rng.normal()),
                                  float(.4 - x[0] + .1*rng.normal())]})
    return domain, rows


def test_recommendation_uses_only_prefix_and_is_idempotent(test_root, monkeypatch):
    domain, rows = _responses()
    def forbidden(*_args, **_kwargs):
        raise AssertionError("analytic benchmark truth queried during recommendation")
    monkeypatch.setattr(TanStressBenchmark, "mean_response", forbidden)
    monkeypatch.setattr(TanStressBenchmark, "violation_probability", forbidden)
    monkeypatch.setattr(TanStressBenchmark, "reference_designs", forbidden)
    path = test_root / "recommendation_128.json"
    saved = terminal.save_checkpoint_recommendation(
        path, rows[:128], domain, [1.1, 4.], problem_code=1,
        geometry_seed=2026100419, checkpoint=128)
    assert saved == json.loads(path.read_text(encoding="utf-8"))
    assert saved["training_responses"] == 128
    assert saved["selection_paths"] == 2048
    assert saved["nominal_validation_replications"] == 512
    assert saved["response_prefix"] == rows[:128]
    assert len(saved["recommended_designs"]) <= 8
    assert saved["recommended_designs"] == [
        saved["visited_designs"][index] for index in saved["recommended_indices"]]
    monkeypatch.setattr(terminal, "fit_prefix_objectives", forbidden)
    assert terminal.save_checkpoint_recommendation(
        path, rows[:128], domain, [1.1, 4.], problem_code=1,
        geometry_seed=2026100419, checkpoint=128) == saved
    altered = [dict(row) for row in rows[:128]]
    altered[-1]["response"] = [*altered[-1]["response"][:2], .987]
    with pytest.raises(ValueError, match="differs from response prefix"):
        terminal.save_checkpoint_recommendation(
            path, altered, domain, [1.1, 4.], problem_code=1,
            geometry_seed=2026100419, checkpoint=128)


def test_checkpoint_requires_exact_response_count(test_root):
    domain, rows = _responses()
    with pytest.raises(ValueError, match="checkpoint must match"):
        terminal.save_checkpoint_recommendation(
            test_root / "wrong.json", rows[:159], domain, [1.1, 4.],
            problem_code=1, geometry_seed=2026100419, checkpoint=160)


@pytest.mark.parametrize("checkpoint", [160, 192])
def test_later_recommendations_fit_their_own_response_prefix(test_root, checkpoint):
    domain, rows = _responses()
    path = test_root / f"recommendation_{checkpoint}.json"
    saved = terminal.save_checkpoint_recommendation(
        path, rows[:checkpoint], domain, [1.1, 4.], problem_code=1,
        geometry_seed=2026100419, checkpoint=checkpoint)
    assert saved["training_responses"] == checkpoint
    assert saved["response_prefix"] == rows[:checkpoint]
    assert saved["visited_designs"] == [row["design"] for row in rows[::8][:16]]
    assert saved["recommended_designs"] == [
        saved["visited_designs"][index] for index in saved["recommended_indices"]]


def _full_prefix_fixture():
    domain, rows = _responses()
    designs = [row["design"] for row in rows[::8][:16]]
    rng = np.random.default_rng(422)
    for call in range(193, 514):
        design = designs[(call-193) % 16]
        x = domain.normalize(design)
        rows.append({"call": call, "design": design,
                     "response": [float(.15+x[0]+.06*rng.normal()),
                                  float(1.8-x[0]+.2*sum(x[1:])+.06*rng.normal()),
                                  float(.4-x[0]+.1*rng.normal())]})
    rows[-1]["response"] = [999., 999., 999.]
    return domain, rows


@pytest.mark.parametrize("calls,anchor", [(511, 384), (512, 512), (513, 512)])
def test_shared_objective_helper_uses_current_refit_anchor(monkeypatch, calls, anchor):
    domain, rows = _full_prefix_fixture()
    stats, observations = step._history(rows[:calls], domain)
    fits, updates = [], []

    def fit(x, counts, means, sse, **kwargs):
        fits.append((int(sum(counts)), kwargs))
        return object()

    def update(model, x, counts, means, sse, **kwargs):
        updates.append((int(sum(counts)), kwargs))
        return model

    monkeypatch.setattr(step, "fit_objective", fit)
    monkeypatch.setattr(step, "update_objective", update)
    models, actual_anchor = step.fit_prefix_objectives(stats, observations, domain)
    assert len(models) == 2
    assert actual_anchor == anchor
    assert fits == [(anchor, {"residual": True, "ard": False})]*2
    assert updates == ([] if calls == anchor else [(calls, {"refit": False})]*2)


def test_checkpoint_512_refits_current_prefix_and_excludes_future_response(test_root, monkeypatch):
    domain, rows = _full_prefix_fixture()
    objective_counts, constraint_counts = [], []
    actual_fit = step.fit_objective
    actual_constraint_fit = terminal.fit_constraint_risk

    def fit(x, counts, means, sse, **kwargs):
        objective_counts.append(int(sum(counts)))
        assert np.max(means) < 999.
        return actual_fit(x, counts, means, sse, **kwargs)

    def constraint_fit(x, designs, raw_g, **kwargs):
        constraint_counts.append((len(raw_g), kwargs))
        assert np.max(raw_g) < 999.
        return actual_constraint_fit(x, designs, raw_g, **kwargs)

    monkeypatch.setattr(step, "fit_objective", fit)
    monkeypatch.setattr(terminal, "fit_constraint_risk", constraint_fit)
    saved = terminal.save_checkpoint_recommendation(
        test_root / "recommendation_512.json", rows[:512], domain, [1.1, 4.],
        problem_code=1, geometry_seed=2026100423, checkpoint=512,
        stream=20261205, risk_policy="G1")
    assert objective_counts == [512, 512]
    assert constraint_counts == [(512, {"residual": False, "heteroscedastic": True})]
    assert saved["response_prefix"] == rows[:512]
    assert saved["risk_policy"] == "G1"
    assert saved["checkpoint"] == saved["training_responses"] == 512
    assert saved["terminal_stream"] == 20261205
    assert saved["selection_paths"] == 2048
