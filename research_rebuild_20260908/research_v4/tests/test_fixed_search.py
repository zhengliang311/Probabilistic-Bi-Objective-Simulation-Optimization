from copy import deepcopy
from dataclasses import replace
from datetime import datetime
import json
from pathlib import Path

import numpy as np
import pytest

from research_v4 import fixed_search
from research_v4.continue_tan_search import restore_candidate_rng
from research_v4.discrete import DiscreteDomain
from research_v4.fixed_search import SearchConfig, run_fixed_search
from research_v4.problem import DiscreteProblemSpec
from research_v4.statistics import ReplicateStatistics


@pytest.fixture
def workspace_output():
    # Ordinary workspace directory creation is supported by this Windows
    # runtime; pytest's private-mode temporary directories are not readable.
    path = (Path(__file__).resolve().parents[2] / "outputs" /
            ("fixed_search_integration_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    path.mkdir()
    return path


def _configuration(origin_rule="observed", weight_rule="standard", terminal_archive_rule="chronological"):
    return SearchConfig(total_calls=160, initial_designs=4, replications=4,
                        max_selected=2, validation_replications=64, delta=.2,
                        refit_every=2, global_proposals=4, guided_proposals=8,
                        archive_cap=8, search_paths=2, terminal_samples=16,
                        origin_rule=origin_rule, weight_rule=weight_rule,
                        terminal_archive_rule=terminal_archive_rule)


def _response(design, rng):
    z = np.asarray(design) / 10
    noise = rng.normal(0, .03, 2)
    return (float(z[0] + .2*z[1] + noise[0]),
            float(1-z[0] + .5*z[1]**2 + noise[1]),
            1. if rng.random() < .08 else -1.)


@pytest.mark.parametrize("origin_rule,weight_rule,terminal_archive_rule", [
    ("observed", "standard", "chronological"), ("sample_min", "standard", "chronological"),
    ("sample_min", "extreme", "chronological"), ("sample_min", "standard", "predicted_front")])
def test_real_search_fixes_shortlist_before_independent_validation(workspace_output, monkeypatch, origin_rule, weight_rule, terminal_archive_rule):
    output = workspace_output / "complete"
    spec = DiscreteProblemSpec(DiscreteDomain((range(11), range(11))), .4)
    stats = ReplicateStatistics()
    monkeypatch.setattr(fixed_search, "ReplicateStatistics", lambda: stats)
    learning_rng, validation_rng = np.random.default_rng(413), np.random.default_rng(414)
    calls = dict(learning=0, validation=0)
    saved_stats = []

    def learning(design):
        assert calls["validation"] == 0
        calls["learning"] += 1
        return _response(design, learning_rng)

    def validation(design):
        assert calls["learning"] == 32
        selected = json.loads((output / "selection.json").read_text(encoding="utf-8"))
        assert list(design) in selected["designs"]
        assert selected["learning_calls"] == 32
        assert stats.n_observations == 32
        if not saved_stats:
            saved_stats.append(deepcopy(stats))
        calls["validation"] += 1
        return _response(design, validation_rng)

    summary = run_fixed_search(spec, learning, validation, (2., 2.), output, _configuration(origin_rule, weight_rule, terminal_archive_rule),
                               np.random.default_rng(410), np.random.default_rng(411),
                               np.random.default_rng(412))
    assert summary["status"] == "completed"
    assert calls["validation"] == 64 * len(summary["validation"]) > 0
    assert summary["attempted"] == summary["completed"] == sum(calls.values()) <= 160
    assert summary["phase_attempted"] == {"initialization": 16, "learning": 16,
                                            "validation": calls["validation"]}
    assert summary["learning_designs"] == 8
    assert summary["learning_first_evaluations"] + summary["learning_repeated_evaluations"] == 32
    assert stats == saved_stats[0]
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(row["weight_rule"] == weight_rule and row["origin_rule"] == origin_rule
               for row in events if row["event"] in ("candidate", "terminal_candidates"))
    assert next(row for row in events if row["event"] == "terminal_candidates")["terminal_archive_rule"] == terminal_archive_rule
    responses = [row for row in events if row["event"] == "responses"]
    assert sum(len(row["values"]) for row in responses) == summary["completed"]
    # Replay each physical stream separately: validation neither reuses nor
    # continues the training stream, and all logged vectors are actual responses.
    replay = {"learning": np.random.default_rng(413), "validation": np.random.default_rng(414)}
    for row in responses:
        rng = replay["validation" if row["phase"] == "validation" else "learning"]
        expected = [_response(row["design"], rng) for _ in row["values"]]
        np.testing.assert_allclose(row["values"], expected, rtol=0, atol=0)


def test_failed_learning_call_is_charged_and_partial_batch_is_retained(workspace_output):
    output = workspace_output / "partial_failure"
    spec = DiscreteProblemSpec(DiscreteDomain((range(11), range(11))), .4)
    rng = np.random.default_rng(413)
    attempts = []

    def learning(design):
        attempts.append(design)
        if len(attempts) == 18:
            raise RuntimeError("intentional simulator failure")
        return _response(design, rng)

    def validation(design):
        pytest.fail("validation cannot start after a failed learning call")

    with pytest.raises(RuntimeError, match="intentional simulator failure"):
        run_fixed_search(spec, learning, validation, (2., 2.), output, _configuration(),
                         np.random.default_rng(410), np.random.default_rng(411),
                         np.random.default_rng(412))
    failure = json.loads((output / "failure.json").read_text(encoding="utf-8"))
    assert failure["attempted"] == 18
    assert failure["completed"] == 17
    assert failure["phase_attempted"] == {"initialization": 16, "learning": 2}
    assert not (output / "selection.json").exists()
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    responses = [row for row in events if row["event"] == "responses"]
    assert sum(len(row["values"]) for row in responses) == 17
    assert responses[-1]["phase"] == "learning"
    assert len(responses[-1]["values"]) == 1
    assert responses[-1]["attempted"] == 18


@pytest.mark.parametrize("origin_rule,weight_rule,terminal_archive_rule", [
    ("observed", "standard", "chronological"), ("sample_min", "standard", "chronological"),
    ("sample_min", "extreme", "chronological"), ("sample_min", "standard", "predicted_front")])
def test_resume_full_refit_failure_preserves_streams_calls_and_complete_path(workspace_output, monkeypatch, origin_rule, weight_rule, terminal_archive_rule):
    source, resumed, uninterrupted = (workspace_output / name for name in ("fit_failure", "resumed", "uninterrupted"))
    spec = DiscreteProblemSpec(DiscreteDomain((range(11), range(11))), .4)
    config = _configuration(origin_rule, weight_rule, terminal_archive_rule)
    learning_rng, validation_rng = np.random.default_rng(413), np.random.default_rng(414)
    candidate_rng = np.random.default_rng(411)
    learning_designs, validation_designs = [], []
    state = {"output": source, "resuming": False}
    prior_designs = set()

    def learning(design):
        if state["resuming"]:
            assert design not in prior_designs
        learning_designs.append(design)
        return _response(design, learning_rng)

    def validation(design):
        assert len(learning_designs) == 32
        selection = json.loads((state["output"] / "selection.json").read_text(encoding="utf-8"))
        assert selection["learning_calls"] == 32
        assert list(design) in selection["designs"]
        validation_designs.append(design)
        return _response(design, validation_rng)

    original_fit = fixed_search.fit_risk
    risk_fit_calls, captured = [], {}

    def fail_at_full_refit(*args, **kwargs):
        risk_fit_calls.append(int(np.sum(args[1])))
        if len(risk_fit_calls) == 3:
            assert risk_fit_calls[-1] == 24
            captured["candidate"] = deepcopy(candidate_rng.bit_generator.state)
            captured["learning"] = deepcopy(learning_rng.bit_generator.state)
            raise RuntimeError("intentional full-refit failure")
        return original_fit(*args, **kwargs)

    with monkeypatch.context() as local_patch:
        local_patch.setattr(fixed_search, "fit_risk", fail_at_full_refit)
        with pytest.raises(RuntimeError, match="intentional full-refit failure"):
            run_fixed_search(spec, learning, validation, (2., 2.), source, config,
                             np.random.default_rng(410), candidate_rng, np.random.default_rng(412))
    failure = json.loads((source / "failure.json").read_text(encoding="utf-8"))
    assert failure["attempted"] == failure["completed"] == len(learning_designs) == 24
    assert not validation_designs
    assert not (source / "selection.json").exists()
    prior_designs.update(learning_designs)
    restored = restore_candidate_rng(source, spec.domain, np.random.default_rng(411), config, .4)
    assert restored.bit_generator.state == captured["candidate"]
    assert learning_rng.bit_generator.state == captured["learning"]
    state.update(output=resumed, resuming=True)
    summary = run_fixed_search(spec, learning, validation, (2., 2.), resumed, config,
                               np.random.default_rng(410), restored, np.random.default_rng(412),
                               resume_from=source)
    assert summary["prior_attempted"] == 24
    assert summary["attempted"] == summary["completed"] == 160
    assert summary["fresh_attempted"] == 136
    assert len(learning_designs) == 32
    assert len(validation_designs) == 128
    assert summary["phase_attempted"] == {"initialization": 16, "learning": 16, "validation": 128}

    # An uninterrupted same-seed run must have the same actions, responses and
    # final selection. This detects proposal-stream or refit-cadence drift.
    full_learning_rng, full_validation_rng = np.random.default_rng(413), np.random.default_rng(414)
    run_fixed_search(spec, lambda d: _response(d, full_learning_rng),
                     lambda d: _response(d, full_validation_rng), (2., 2.), uninterrupted, config,
                     np.random.default_rng(410), np.random.default_rng(411), np.random.default_rng(412))

    def decisions_and_responses(directory):
        rows = [json.loads(line) for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        return [row for row in rows if row["event"] in ("decision", "responses")]

    assert decisions_and_responses(resumed) == decisions_and_responses(uninterrupted)
    selected = [json.loads((directory / "selection.json").read_text(encoding="utf-8"))
                for directory in (resumed, uninterrupted)]
    assert selected[0] == selected[1]


def test_terminal_archive_rule_leaves_learning_and_new_terminal_candidates_unchanged(workspace_output, monkeypatch):
    spec = DiscreteProblemSpec(DiscreteDomain((range(11), range(11))), .4)
    original_replace = fixed_search.replace_terminal_archive
    comparisons = []
    for rule in ("chronological", "predicted_front"):
        output = workspace_output / rule
        learning_rng, validation_rng = np.random.default_rng(413), np.random.default_rng(414)
        candidate_rng = np.random.default_rng(411)
        calls = {"learning": 0, "validation": 0}

        def learning(design):
            calls["learning"] += 1
            return _response(design, learning_rng)

        def validation(design):
            calls["validation"] += 1
            return _response(design, validation_rng)

        def replace_at_terminal(*args, **kwargs):
            assert calls == {"learning": 32, "validation": 0}
            return original_replace(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(fixed_search, "replace_terminal_archive", replace_at_terminal)
            run_fixed_search(spec, learning, validation, (2., 2.), output,
                             replace(_configuration("sample_min", "standard", rule), archive_cap=4),
                             np.random.default_rng(410), candidate_rng, np.random.default_rng(412))
        events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        learning_events = [row for row in events if row["event"] in ("decision", "responses", "candidate")
                           and row.get("phase") != "validation"]
        designs = {tuple(row["design"]) for row in learning_events if row["event"] == "decision"}
        pool = json.loads((output / "selection.json").read_text(encoding="utf-8"))["pool_designs"]
        assert sum(tuple(point) in designs for point in pool) == 4
        comparisons.append((learning_events, [point for point in pool if tuple(point) not in designs],
                            candidate_rng.bit_generator.state))
    assert comparisons[0] == comparisons[1]
