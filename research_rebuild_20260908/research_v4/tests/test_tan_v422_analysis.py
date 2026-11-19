"""Synthetic records verify completion timing and full-budget scoring outputs."""

import json
from pathlib import Path
import shutil
from uuid import uuid4

import pytest

from research_v4 import analyze_tan_v422_full_budget as subject
from research_v4.validate_tan_v422_full_budget import ROOT


@pytest.fixture
def test_root():
    output = ROOT / "outputs"
    path = output / f"_v422_analysis_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        if output.resolve() not in path.resolve().parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(path)


def _put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _forbidden(*_args, **_kwargs):
    raise AssertionError("benchmark constructed before all records passed")


def _completion(validation_calls=0):
    return {"arms": 12, "search_completed_calls": 48384,
            "validation_completed_calls": validation_calls,
            "validation_attempted_calls": validation_calls,
            "failed_or_unresolved_calls": 0, "total_attempted_calls": 48384+validation_calls,
            "validation_stream": 20261206}


def test_missing_complete_validation_stops_before_benchmark_or_search_reads(test_root, monkeypatch):
    monkeypatch.setattr(subject, "TanStressBenchmark", _forbidden)
    monkeypatch.setattr(subject, "_domain", _forbidden)
    with pytest.raises(FileNotFoundError):
        subject.analyze(test_root)


def test_incomplete_raw_validation_stops_before_benchmark_construction(test_root, monkeypatch):
    _put(test_root / "validation_completion.json", _completion(49152))
    _put(test_root / "completion.json", {
        "blocks": 6, "arms_per_block": 2, "shared_calls": 768,
        "learning_calls": 47616, "actual_search_calls": 48384,
        "terminal_validation_calls": 0, "unresolved_attempts": 0, "response_stream": 20261201})
    problem, seed, policy = "RZDT1", 2026100423, "G0"
    block = test_root / f"{problem}_{seed}"
    _put(block / "protocol.json", subject._protocol(problem, seed))
    _put(block / "geometry.json", {"panel": [[1]*5]})
    rows = [{"call": call, "design": [0]*5, "response": [.1, .2, -.1]}
            for call in range(1, 4097)]
    recommendation = {"recommended_designs": [[0]*5], "response_prefix": rows}
    monkeypatch.setattr(subject, "_shared_rows", lambda *_args: rows[:128])
    monkeypatch.setattr(subject, "_checked_arm", lambda *_args: (rows, {}))
    monkeypatch.setattr(subject, "_checked_checkpoints", lambda *_args: ({4096: recommendation}, {}))
    monkeypatch.setattr(subject, "TanStressBenchmark", _forbidden)
    item = {"problem": problem, "geometry_seed": seed, "policy": policy,
            "recommendation": recommendation, "reference": subject._protocol(problem, seed)["reference"]}
    validation = block / policy / "validation"
    _put(validation / "input.json", item)
    with (validation / "responses_0.jsonl").open("w", encoding="utf-8") as handle:
        for number in range(1, 512):
            handle.write(json.dumps({"replication": number, "design": [0]*5,
                                     "response": [.1, .2, -.1]})+"\n")
    with pytest.raises(ValueError, match="512 complete responses"):
        subject.analyze(test_root)


def test_all_new_checkpoint_prefixes_are_checked_without_truth(test_root, monkeypatch):
    problem, seed, policy = "RZDT1", 2026100423, "G1"
    domain = subject._domain(problem)
    geometry = {"panel": [[1]*5]}
    rows = [{"call": call, "design": [0]*5, "response": [.1, .2, -.1]}
            for call in range(1, 4097)]
    folder = test_root / f"{problem}_{seed}"
    for checkpoint in subject.CHECKPOINTS:
        recommendation = {
            "response_prefix": rows[:checkpoint], "checkpoint": checkpoint,
            "training_responses": checkpoint, "risk_policy": policy,
            "terminal_stream": 20261205, "problem_code": 1, "geometry_seed": seed,
            "reference": list(subject._protocol(problem, seed)["reference"]),
            "nominal_validation_replications": 512, "max_selected": 8,
            "validation_cutoff_used_in_working_rule": 13,
            "visited_designs": [[0]*5], "recommended_indices": [0], "recommended_designs": [[0]*5]}
        _put(folder / policy / f"recommendation_{checkpoint}.json", recommendation)
        shadow = {"phase": "checkpoint", "arm": policy, "training_responses": checkpoint,
                  "selected_design": None,
                  "points": [{"design": list(point), "visited": point == (0,)*5,
                              policy: {"p_hat": .02, "Q": .98, "mean_q95": -.1}}
                             for point in subject._panel_designs(geometry, domain)]}
        _put(folder / policy / f"shadow_terminal_{checkpoint}.json", shadow)
    monkeypatch.setattr(subject, "TanStressBenchmark", _forbidden)
    recommendations, _ = subject._checked_checkpoints(folder, geometry, domain, problem, seed, policy, rows)
    assert tuple(recommendations) == (128, 512, 1024, 2048, 4096)
    altered = recommendations[4096]
    altered["response_prefix"][-1]["response"][2] += 1.
    _put(folder / policy / "recommendation_4096.json", altered)
    with pytest.raises(ValueError, match="exact search prefix"):
        subject._checked_checkpoints(folder, geometry, domain, problem, seed, policy, rows)


def test_full_budget_outputs_keep_expected_and_actual_retention_separate(monkeypatch):
    class FakeBenchmark:
        def __init__(self, *_args):
            pass

        def reference_designs(self):
            return ((0,), (1,))

        def violation_probability(self, design):
            return .2 if design[0] == 2 else .01

        def mean_response(self, design):
            return ((.4, .4, -1.), (.2, .8, -1.), (0., 0., 1.))[design[0]]

        def noise_scale(self, design):
            return .05

    experiment = []
    for problem in subject.PROBLEMS:
        for seed in subject.SEEDS:
            for policy in subject.POLICIES:
                designs = [[0], [2]] if policy == "G0" else [[0], [1], [2]]
                rows = [{"call": call, "design": [call % 3], "response": [.1, .2, -.1]}
                        for call in range(1, 4097)]
                recommendations = {checkpoint: {
                    "visited_designs": [[0], [1], [2]], "recommended_designs": designs,
                    "response_prefix": rows[:checkpoint]} for checkpoint in subject.CHECKPOINTS}
                points = [{"design": [index], "mean_response": list(FakeBenchmark().mean_response((index,))),
                           "accepted": index == 0} for index in (0, 2) if [index] in designs]
                if policy == "G1":
                    points.append({"design": [1], "mean_response": [.2, .8, -1.], "accepted": False})
                result = {"accepted_designs": [[0]], "physical_completed_calls": 512*len(designs), "points": points}
                shadows = {checkpoint: {"points": [{"design": [0], "visited": False,
                                                    policy: {"p_hat": .02, "Q": .98, "mean_q95": -.9}}]}
                           for checkpoint in subject.CHECKPOINTS}
                experiment.append({"problem": problem, "geometry_seed": seed, "policy": policy,
                                   "reference": [1.1, 1.1], "recommendation": recommendations[4096],
                                   "recommendations": recommendations, "shadows": shadows, "panel_size": 1,
                                   "validation": result, "search_summary": {
                                       "new_learning_calls": 17, "repeat_learning_calls": 3951,
                                       "all_zero_kg_fallback_decisions": 2,
                                       "decision_compute_seconds": {"fit": 1., "candidate": 2., "selection": 3., "evaluation": 4., "total": 10.},
                                       "recorded_search_runtime": {"recorded_process_wall_seconds": 11.,
                                                                   "recorded_peak_working_set_bytes": 100, "runtime_segments": 1}}})
    calls = sum(item["validation"]["physical_completed_calls"] for item in experiment)
    monkeypatch.setattr(subject, "_checked_experiment", lambda *_args: (experiment, _completion(calls)))
    monkeypatch.setattr(subject, "TanStressBenchmark", FakeBenchmark)
    scored = subject.analyze("unused synthetic records")
    assert scored["physical_accounting"]["search_completed_calls"] == 48384
    assert scored["physical_accounting"]["learning_calls"] == 47616
    assert scored["physical_accounting"]["shared_initial_calls"] == 768
    assert scored["physical_accounting"]["planned_total_calls_upper"] == 97536
    assert scored["logical_budget_upper_per_arm"] == 8192
    assert len(scored["paired_blocks"]) == 6
    for pair in scored["paired_blocks"]:
        assert pair["recommended_expected_hv_ratio"]["G1"] > pair["recommended_expected_hv_ratio"]["G0"]
        assert pair["actual_returned_true_feasible_hv_ratio"]["G1"] == pair["actual_returned_true_feasible_hv_ratio"]["G0"]
    for arm in scored["arms"]:
        assert tuple(arm["checkpoints"]) == ("128", "512", "1024", "2048", "4096")
        assert arm["logical_search_calls"] == 4096
        assert arm["physical_learning_calls"] == 3968
        assert arm["new_learning_calls"]+arm["repeat_learning_calls"] == 3968
        assert "decisions" not in arm


def test_interrupted_runtime_is_reported_as_lower_bound(tmp_path):
    records = [{"elapsed_seconds": 100., "peak_working_set_bytes": 80},
               {"elapsed_seconds": 200., "peak_working_set_bytes": 120,
                "elapsed_seconds_is_lower_bound": True}]
    (tmp_path / "runtime_segments.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    cost = subject._runtime_cost(tmp_path)
    assert cost["recorded_process_wall_seconds"] == 300.
    assert cost["recorded_peak_working_set_bytes"] == 120
    assert cost["wall_seconds_is_lower_bound"] is True
