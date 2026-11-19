from fractions import Fraction as F
import json
from pathlib import Path
import uuid

import pytest

from research_v3.continuous_reference import ContinuousLocationLearner, _outer_sublevel, _exp_partial
from research_v3.run_continuous_reference import _public_problem, _quantize, _ScalarEnvironment, run


def test_outer_roots_keep_tangency_and_correct_sides():
    domain = (F(-3), F(4))
    # x^2 - x + 1 <= 3 has exact roots -1 and 2.
    low, high = _outer_sublevel(F(1), F(-1), F(1), domain)
    assert low <= -1 <= high and low <= 2 <= high
    assert -1 - low <= F(7, 2**64) and high - 2 <= F(7, 2**64)
    low, high = _outer_sublevel(F(1), F(-2), F(4), domain)
    assert low <= 1 <= high  # A singleton sublevel cannot be discarded.
    assert _outer_sublevel(F(1), F(0), F(4), domain) is None
    assert _exp_partial(F(3), 8) > 20


def test_prediction_is_pre_response_and_interval_error_has_safe_direction():
    model = ContinuousLocationLearner(**_public_problem())
    prepared = model.prepare(0)
    assert F(prepared["prediction_location"]) == 0
    with pytest.raises(RuntimeError):
        model.prepare(1)
    with pytest.raises(ValueError):
        model.observe_interval(1, F(0), F(0))
    center, radius = F(-7, 20), F(1, 1000)
    model.observe_interval(0, center, radius)
    variance = F(3, 100)**2
    assert model.A == 1 / (2 * variance)
    assert model.B == -F(1, 20) / variance
    assert model.C == -radius * F(2, 5) / variance
    assert F(model.prepare(1)["prediction_location"]) == F(1, 20)
    with pytest.raises(TypeError):
        model.observe_interval(1, -.33, F(0))


def test_empty_confidence_set_is_absorbing_and_abstains():
    model = ContinuousLocationLearner(**_public_problem())
    for key in range(3):
        model.prepare(key)
        model.observe_interval(key, model.means[key] + 10, F(0))
    assert model.outer_interval is None
    assert model.recommend()["keys"] == []
    assert model.probability_lower_bounds() == [F(0)] * 16
    with pytest.raises(ValueError):
        model.prepare(0)


def test_tail_bound_uses_worst_endpoint_and_exact_threshold_comparison():
    model = ContinuousLocationLearner((F(-1, 10), F(-3, 20), F(1, 10)),
                                      (F(1, 20),) * 3, ((F(1, 3), F(1, 3)),) * 3)
    model.outer_interval = (F(-1, 10), F(0))
    bounds = model.probability_lower_bounds()
    assert bounds[0] < F(19, 20) < bounds[1]
    assert bounds[2] == 0
    assert model.recommend()["candidate_keys"] == [1]


def test_quantization_and_exact_repeated_call_protection():
    for response in (-1e5, -0.1, -0.0, 0.0, .1, 1e5):
        midpoint, radius = _quantize(response, F(1, 2**20))
        assert abs(F.from_float(response) - midpoint) <= radius
    problem = _public_problem()
    environment = _ScalarEnvironment(problem["means"], problem["standard_deviations"], F(0), seed=1, regime="correct_gaussian")
    environment.observe(0)
    with pytest.raises(ValueError):
        environment.observe(0)
    environment.independent_evaluation(0, 0)
    with pytest.raises(ValueError):
        environment.independent_evaluation(0, 0)


def test_small_runner_freezes_before_evaluation_and_refuses_overwrite():
    base = Path(__file__).resolve().parents[2] / "audit" / "continuous_tests"
    base.mkdir(parents=True, exist_ok=True)
    output = base / uuid.uuid4().hex
    summary = run(output, seeds=1, budget=2, evaluation_draws=1)
    assert summary["total_runs"] == 2 and summary["total_online_calls"] == 4
    events = [json.loads(line) for line in (output / "execution_events.jsonl").read_text(encoding="utf-8").splitlines()]
    frozen = set()
    reservations = set()
    completed = set()
    for event in events:
        identity = (event["run_id"], event.get("iteration"))
        if event["state"] == "online_reserved":
            assert identity not in reservations
            reservations.add(identity)
        elif event["state"] == "online_completed":
            assert identity in reservations
            completed.add(identity)
        elif event["state"] == "inference_updated":
            assert identity in completed
        elif event["state"] == "recommendation_frozen":
            frozen.add(event["run_id"])
        elif event["state"] == "evaluation_reserved":
            assert event["run_id"] in frozen
    old_protocol = (output / "protocol.json").read_bytes()
    with pytest.raises(FileExistsError):
        run(output, seeds=1, budget=2, evaluation_draws=1)
    assert (output / "protocol.json").read_bytes() == old_protocol
