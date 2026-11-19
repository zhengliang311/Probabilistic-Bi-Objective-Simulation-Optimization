from datetime import datetime
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from research_v4 import sequential_kg_search as search
from research_v4.candidates import CandidateProposal
from research_v4.discrete import DiscreteDomain
from research_v4.problem import DiscreteProblemSpec
from research_v4.terminal import TerminalSelection


@pytest.fixture
def output_root():
    path = Path(__file__).resolve().parents[2] / "outputs" / (
        "sequential_kg_test_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    path.mkdir()
    return path


def _config():
    return search.SequentialKGConfig(
        total_calls=32, initial_designs=4, initial_replications=2,
        max_selected=2, validation_replications=4, objective_refit_every=128,
        risk_amplitude_every=8, global_proposals=12, guided_proposals=12,
        archive_cap=32, search_paths=2, selection_paths=4, fantasies=2, evaluation_paths=8)


def _factory(calls):
    def factory(rng):
        def simulator(design):
            z = np.asarray(design) / 100
            noise = rng.normal(0., .04, 2)
            value = (z[0] + noise[0], .8 - z[0] + .2 * z[1] + noise[1],
                     1. if rng.random() < .1 else -1.)
            calls.append((design, value))
            return value
        return simulator
    return factory


def _scorer(proposal, objectives, risk, observed, rngs, reference, config, alpha):
    step = objectives[0].diagnostics["training_replicates"] - config.initialization_calls
    # Consume each integration stream to make resume errors visible in both
    # the choice and saved scores without expensive KG integration in this test.
    randoms = [rngs[name].random() for name in ("selection", "fantasy", "evaluation")]
    eligible = [i for i, point in enumerate(proposal.pool_designs)
                if (point in observed) == bool(step % 2)]
    index = eligible[int(randoms[0] * len(eligible))]
    return index, {"test_randoms": randoms, "actions": []}


def _run(output, calls, *, steps, resume=False, fallback=False, scorer=_scorer, numeric_rule="legacy"):
    return search.run_sequential_kg(
        DiscreteProblemSpec(DiscreteDomain((range(101),) * 2), .05), _factory(calls), [1.5, 1.5],
        output, config=replace(_config(), zero_utility_fallback=fallback, kg_numeric_rule=numeric_rule),
        seed=90217, max_new_learning_calls=steps,
        resume=resume, action_scorer=scorer)


def _events(output):
    return [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]


def test_single_response_calls_and_risk_cadence_without_validation(output_root):
    calls = []
    output = output_root / "eight"
    result = _run(output, calls, steps=8)
    assert len(calls) == result["attempted"] == result["completed"] == 16
    assert result["phase_attempted"] == {"initialization": 8, "learning": 8}
    assert result["validation_calls"] == 0 and result["status"] == "paused_learning"
    events = _events(output)
    responses = [row for row in events if row["event"] == "responses"]
    assert all(len(row["values"]) == 1 for row in responses)
    assert not (output / "selection.json").exists()
    counts = {}
    for row in responses:
        key = tuple(row["design"])
        counts[key] = counts.get(key, 0) + 1
        if row["phase"] == "initialization":
            assert counts[key] <= 2
    assert 1 in counts.values()
    assert max(counts.values()) > 2
    models = [row for row in events if row["event"] == "model"]
    assert [row["calls"] for row in models if row["risk_amplitude_reselected"]] == [8, 16]
    assert [row["calls"] for row in models if row["objective_full_refit"]] == [8]
    for row in models[1:]:
        for j in range(2):
            for key in ("output_offset", "output_scale", "pooled_within_noise_variance",
                        "feature_variance", "residual_variance", "residual_lengthscale"):
                assert row["objectives"][j][key] == models[0]["objectives"][j][key]


def test_pause_resume_matches_uninterrupted_next_actions_responses_and_rngs(output_root):
    uninterrupted, continued = output_root / "uninterrupted", output_root / "continued"
    complete_calls, continued_calls = [], []
    _run(uninterrupted, complete_calls, steps=8)
    _run(continued, continued_calls, steps=3)
    resumed = _run(continued, continued_calls, steps=5, resume=True)
    assert complete_calls == continued_calls
    assert resumed["new_learning_calls_this_invocation"] == 5
    for kind in ("decision", "responses", "action_scores"):
        assert [row for row in _events(uninterrupted) if row["event"] == kind] == [
            row for row in _events(continued) if row["event"] == kind]
    checkpoints = [json.loads((directory / "checkpoint.json").read_text(encoding="utf-8"))
                   for directory in (uninterrupted, continued)]
    assert checkpoints[0]["rng_states"] == checkpoints[1]["rng_states"]
    assert checkpoints[0]["last_objective_refit_calls"] == checkpoints[1]["last_objective_refit_calls"] == 8
    for j in range(2):
        for key in ("output_offset", "output_scale", "pooled_within_noise_variance", "residual_lengthscale"):
            assert checkpoints[0]["last_model"]["objectives"][j][key] == checkpoints[1]["last_model"]["objectives"][j][key]


def test_response_is_not_repeated_after_model_update_failure(output_root, monkeypatch):
    original = search._update_models
    calls = []
    output = output_root / "pending_response"

    def fail_after_response(stats, domain, config, current_calls, *args, **kwargs):
        if current_calls == 9:
            raise RuntimeError("intentional model update failure")
        return original(stats, domain, config, current_calls, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(search, "_update_models", fail_after_response)
        with pytest.raises(RuntimeError, match="intentional model"):
            _run(output, calls, steps=2)
    checkpoint = json.loads((output / "checkpoint.json").read_text(encoding="utf-8"))
    assert checkpoint["stage"] == "response_saved" and checkpoint["completed"] == len(calls) == 9
    _run(output, calls, steps=1, resume=True)
    expected_calls = []
    _run(output_root / "reference", expected_calls, steps=2)
    assert calls == expected_calls
    responses = [row for row in _events(output) if row["event"] == "responses"]
    assert len(responses) == len(calls) == 10
    # A retained older failure record must not block a later clean resume.
    _run(output, calls, steps=0, resume=True)
    assert len(calls) == 10


def test_initialization_checkpoint_resumes_partial_replicates_exactly(output_root, monkeypatch):
    original_replace = Path.replace
    output, calls = output_root / "partial_initialization", []

    def stop_after_third_checkpoint(path, target):
        result = original_replace(path, target)
        if path.name == "checkpoint.tmp.json":
            saved = json.loads(Path(target).read_text(encoding="utf-8"))
            if saved["stage"] == "initializing" and saved["completed"] == 3:
                raise KeyboardInterrupt("controlled interruption after saved initialization response")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", stop_after_third_checkpoint)
        with pytest.raises(KeyboardInterrupt):
            _run(output, calls, steps=2)
    assert len(calls) == 3
    _run(output, calls, steps=2, resume=True)
    expected = []
    _run(output_root / "initialization_reference", expected, steps=2)
    assert calls == expected


def test_unfinished_physical_decision_blocks_uncertain_replay(output_root):
    output, calls = output_root / "unfinished_decision", []
    _run(output, calls, steps=1)
    with (output / "events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"event": "decision", "phase": "learning", "design": [0, 0],
                                 "replications": 1, "calls_before": 9}) + "\n")
    with pytest.raises(ValueError, match="unfinished physical decision"):
        _run(output, calls, steps=1, resume=True)
    assert len(calls) == 9


def test_zero_utility_auxiliary_requires_exact_plateau_and_explicit_configuration():
    proposal = CandidateProposal(((0,), (1,), (2,)), np.array([[0.], [.5], [1.]]),
                                 np.array([1, 2]), (2,), {})
    selected = {"baseline_utility": 0., "actions": [{"posterior_utilities": [0., 0.]},
                                                    {"posterior_utilities": [0., 0.]}]}
    winner, evidence = search._choose_scored_action(proposal, selected, 0, True)
    assert winner == 2
    assert evidence["acquisition"] == "zero_utility_scalarization"
    assert evidence["kg_selected_design"] == (0,) and evidence["fallback_design"] == (2,)
    assert search._choose_scored_action(proposal, selected, 0, False)[0] == 0
    selected["baseline_utility"] = 1e-16
    assert search._choose_scored_action(proposal, selected, 0, True)[0] == 0
    selected["baseline_utility"] = 0.
    selected["actions"][1]["posterior_utilities"][0] = 1e-300
    assert search._choose_scored_action(proposal, selected, 0, True)[0] == 0


def _zero_utility_scorer(proposal, objectives, risk, observed, rngs, reference, config, alpha):
    randoms = [rngs[name].random() for name in ("selection", "fantasy", "evaluation")]
    selected = {"baseline_utility": 0., "actions": [{"posterior_utilities": [0., 0.]}]}
    winner, evidence = search._choose_scored_action(proposal, selected, 0, config.zero_utility_fallback)
    return winner, {**evidence, "actions": [{"kg": 0., "paired_gain": 0.}], "test_randoms": randoms}


def test_fallback_charges_one_fresh_response_and_resumes_identical_streams(output_root):
    full, paused = output_root / "fallback_full", output_root / "fallback_paused"
    all_calls, paused_calls = [], []
    full_result = _run(full, all_calls, steps=3, fallback=True, scorer=_zero_utility_scorer)
    _run(paused, paused_calls, steps=1, fallback=True, scorer=_zero_utility_scorer)
    _run(paused, paused_calls, steps=2, resume=True, fallback=True, scorer=_zero_utility_scorer)
    assert all_calls == paused_calls
    assert full_result["phase_attempted"] == {"initialization": 8, "learning": 3}
    assert full_result["learning_designs"] == 7
    for directory in (full, paused):
        scored = [row for row in _events(directory) if row["event"] == "action_scores"]
        assert len(scored) == 3
        assert all(row["acquisition"] == "zero_utility_scalarization" and row["selected_type"] == "new"
                   for row in scored)
        assert all(row["selected_design"] == row["fallback_design"] for row in scored)
        assert all(row["actions"] == [{"kg": 0., "paired_gain": 0.}] for row in scored)
    checkpoints = [json.loads((directory / "checkpoint.json").read_text(encoding="utf-8"))
                   for directory in (full, paused)]
    assert checkpoints[0]["rng_states"] == checkpoints[1]["rng_states"]


def test_original_protocol_without_fallback_setting_retains_false_on_resume(output_root):
    output, calls = output_root / "legacy_protocol", []
    _run(output, calls, steps=1)
    path = output / "protocol.json"
    protocol = json.loads(path.read_text(encoding="utf-8"))
    protocol["config"].pop("zero_utility_fallback")
    protocol["config"].pop("all_zero_paired_fallback")
    protocol["config"].pop("kg_numeric_rule")
    path.write_text(json.dumps(protocol), encoding="utf-8")
    _run(output, calls, steps=0, resume=True)
    assert len(calls) == 9
    with pytest.raises(ValueError, match="original configuration"):
        _run(output, calls, steps=0, resume=True, fallback=True)
    with pytest.raises(ValueError, match="original configuration"):
        _run(output, calls, steps=0, resume=True, numeric_rule="explicit_active")


def test_all_zero_paired_rule_triggers_with_positive_baseline_and_preserves_scores():
    proposal = CandidateProposal(((0,), (1,), (2,)), np.array([[0.], [.5], [1.]]),
                                 np.array([1, 2]), (2,), {})
    selected = {"baseline_utility": .5, "actions": [{"posterior_utilities": [.5, .5]}]}
    evaluated = [{"action_index": i, "paired_gain": 0., "kg": -.1} for i in range(16)]
    original = json.dumps(evaluated)
    winner, evidence = search._choose_scored_action(
        proposal, selected, 0, False, evaluated_actions=evaluated, all_zero_paired_fallback=True)
    assert winner == 2 and evidence["fallback_design"] == (2,)
    assert evidence["acquisition"] == "all_zero_paired_scalarization"
    assert evidence["fallback_rule"] == "all_zero_paired_gain" and evidence["fallback_triggered"]
    assert evidence["kg_selected_design"] == (0,)
    assert evidence["all_zero_paired_evidence"] == {
        "action_count": 16, "all_paired_gains_exactly_zero": True,
        "paired_gain_min": 0., "paired_gain_max": 0.}
    assert json.dumps(evaluated) == original
    assert search._choose_scored_action(proposal, selected, 0, False, evaluated_actions=evaluated)[0] == 0
    with pytest.raises(ValueError, match="mutually exclusive"):
        replace(_config(), zero_utility_fallback=True, all_zero_paired_fallback=True)


def test_all_zero_paired_rule_rejects_any_nonzero_without_tolerance():
    proposal = CandidateProposal(((0,), (1,)), np.array([[0.], [1.]]), np.array([1]), (1,), {})
    selected = {"baseline_utility": 0., "actions": [{"posterior_utilities": [0., 0.]}]}
    for nonzero in (-1e-300, 1e-300, -.2, .2):
        evaluated = [{"paired_gain": 0.} for _ in range(16)]
        evaluated[7]["paired_gain"] = nonzero
        winner, evidence = search._choose_scored_action(
            proposal, selected, 0, False, evaluated_actions=evaluated, all_zero_paired_fallback=True)
        assert winner == 0 and evidence["acquisition"] == "knowledge_gradient"
        assert not evidence["fallback_triggered"]
        assert not evidence["all_zero_paired_evidence"]["all_paired_gains_exactly_zero"]


def _completed_learning(output, calls):
    spec = DiscreteProblemSpec(DiscreteDomain((range(101),) * 2), .05)
    config = replace(_config(), total_calls=18)
    result = search.run_sequential_kg(
        spec, _factory(calls), [1.5, 1.5], output, config=config, seed=90217,
        max_new_learning_calls=None, action_scorer=_scorer)
    assert result["completed"] == config.learning_calls == 10
    assert result["validation_calls"] == 0 and result["status"] == "learning_complete"
    return spec


def _two_terminal_points(objectives, probabilities, reference, **settings):
    assert objectives.shape[0] == probabilities.shape[0] == 128
    assert settings == {"max_selected": 2, "n_validation": 4, "alpha": .05, "delta": .05}
    return TerminalSelection(np.array([0, 1]), np.array([0., .2, .3]), 0)


def test_finalization_refuses_partial_learning_without_a_validation_call(output_root):
    output, calls = output_root / "not_finished", []
    _run(output, calls, steps=1)
    with pytest.raises(ValueError, match="completed learning and a ready checkpoint"):
        search.finalize_sequential_kg(DiscreteProblemSpec(DiscreteDomain((range(101),) * 2), .05),
                                      _factory(calls), output)
    assert len(calls) == 9 and not (output / "selection.json").exists()


def test_terminal_selection_precedes_validation_and_pause_resume_keeps_fixed_sets(output_root, monkeypatch):
    monkeypatch.setattr(search, "greedy_terminal_selection", _two_terminal_points)
    full, paused = output_root / "final_full", output_root / "final_paused"
    full_calls, paused_calls = [], []
    spec = _completed_learning(full, full_calls)
    _completed_learning(paused, paused_calls)

    def checked_factory(output, calls):
        def factory(rng):
            assert (output / "selection.json").exists()
            return _factory(calls)(rng)
        return factory

    complete = search.finalize_sequential_kg(spec, checked_factory(full, full_calls), full)
    partial = search.finalize_sequential_kg(spec, checked_factory(paused, paused_calls), paused,
                                           max_new_validation_calls=3)
    fixed = (paused / "selection.json").read_text(encoding="utf-8")
    assert partial["status"] == "paused_validation" and partial["validation_calls"] == 3
    assert partial["returned_designs"] is None
    with monkeypatch.context() as patch:
        def forbid(*args, **kwargs):
            raise AssertionError("saved terminal selection must not be recomputed")
        patch.setattr(search, "propose_candidates", forbid)
        patch.setattr(search, "fit_objective", forbid)
        resumed = search.finalize_sequential_kg(spec, checked_factory(paused, paused_calls), paused)
    assert (paused / "selection.json").read_text(encoding="utf-8") == fixed
    assert full_calls == paused_calls and len(full_calls) == 18
    assert complete["phase_attempted"] == resumed["phase_attempted"] == {
        "initialization": 8, "learning": 2, "validation": 8}
    assert resumed["completed"] == resumed["attempted"] == 18
    assert resumed["status"] == "completed" and resumed["unused_reserved_validation"] == 0
    assert all(row["n"] == 4 for row in resumed["validation"])
    events = _events(paused)
    assert next(i for i, row in enumerate(events) if row["event"] == "selection") < next(
        i for i, row in enumerate(events) if row["event"] == "decision" and row["phase"] == "validation")
    assert next(row for row in events if row["event"] == "terminal_candidates")["terminal_archive_rule"] == "predicted_front"
    before = len(paused_calls)
    again = search.finalize_sequential_kg(spec, checked_factory(paused, paused_calls), paused)
    assert len(paused_calls) == before and again["new_validation_calls_this_invocation"] == 0


def test_saved_validation_response_recovers_when_checkpoint_write_fails(output_root, monkeypatch):
    monkeypatch.setattr(search, "greedy_terminal_selection", _two_terminal_points)
    output, reference = output_root / "final_checkpoint_failure", output_root / "final_reference"
    calls, reference_calls = [], []
    spec = _completed_learning(output, calls)
    _completed_learning(reference, reference_calls)
    original_replace = Path.replace

    def fail_checkpoint(path, target):
        if path.name == "checkpoint.tmp.json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["completed"] == 12:
                raise RuntimeError("intentional failure after persisted validation response")
        return original_replace(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail_checkpoint)
        with pytest.raises(RuntimeError, match="persisted validation response"):
            search.finalize_sequential_kg(spec, _factory(calls), output)
    assert len(calls) == 12
    assert json.loads((output / "checkpoint.json").read_text(encoding="utf-8"))["completed"] == 11
    resumed = search.finalize_sequential_kg(spec, _factory(calls), output)
    search.finalize_sequential_kg(spec, _factory(reference_calls), reference)
    assert calls == reference_calls and len(calls) == 18
    assert resumed["new_validation_calls_this_invocation"] == 6
    assert len([row for row in _events(output) if row["event"] == "responses" and row["phase"] == "validation"]) == 8


def test_empty_terminal_set_finishes_without_spending_reserved_validation(output_root, monkeypatch):
    monkeypatch.setattr(search, "greedy_terminal_selection", lambda *args, **kwargs:
                        TerminalSelection(np.array([], dtype=int), np.array([0.]), 0))
    output, calls = output_root / "final_empty", []
    spec = _completed_learning(output, calls)
    answer = search.finalize_sequential_kg(spec, _factory(calls), output)
    assert answer["status"] == "completed" and answer["returned_designs"] == []
    assert answer["validation_calls"] == 0 and answer["unused_reserved_validation"] == 8
    assert len(calls) == 10


def test_explicit_numeric_configuration_is_recorded_and_cannot_change_on_resume(output_root):
    output, calls = output_root / "explicit_numeric", []
    _run(output, calls, steps=1, numeric_rule="explicit_active")
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert protocol["config"]["kg_numeric_rule"] == "explicit_active"
    assert [row["kg_numeric_rule"] for row in _events(output) if row["event"] == "action_scores"] == ["explicit_active"]
    _run(output, calls, steps=0, resume=True, numeric_rule="explicit_active")
    with pytest.raises(ValueError, match="original configuration"):
        _run(output, calls, steps=0, resume=True)
    with pytest.raises(ValueError, match="kg_numeric_rule"):
        replace(_config(), kg_numeric_rule="unknown")
    assert len(calls) == 9


def test_resume_rejects_changed_problem_or_reference_before_a_response(output_root):
    output, calls = output_root / "problem_identity", []
    _run(output, calls, steps=1)
    spec = DiscreteProblemSpec(DiscreteDomain((range(101),) * 2), .05)
    for reference, metadata in (([1.5, 1.5], {"problem": "different"}),
                                ([1.6, 1.5], None)):
        with pytest.raises(ValueError, match="original problem and reference"):
            search.run_sequential_kg(
                spec, _factory(calls), reference, output, config=_config(), seed=90217,
                max_new_learning_calls=1, resume=True, action_scorer=_scorer, metadata=metadata)
    assert len(calls) == 9


def test_score_pool_routes_only_explicit_rule_to_active_selector(monkeypatch):
    from research_v4.terminal import greedy_terminal_selection_active

    x = np.linspace(0., 1., 16)[:, None]
    proposal = CandidateProposal(tuple((i,) for i in range(16)), x, np.arange(8, 16), (8,), {})
    objective = SimpleNamespace(predict=lambda x: {
        "mean": x[:, 0], "covariance": .01 * np.eye(len(x)), "noise_variance": np.full(len(x), .0025)})
    risk = SimpleNamespace(predict=lambda x, **kwargs: {
        "probability": np.full(len(x), .01), "latent_mean": np.full(len(x), -3.),
        "covariance": .1 * np.eye(len(x))})
    received = []
    original = search.conditional_path_kg

    def capture(**kwargs):
        received.append(kwargs)
        return original(**kwargs)

    monkeypatch.setattr(search, "conditional_path_kg", capture)
    for rule in ("legacy", "explicit_active"):
        rngs = {name: np.random.default_rng(i) for i, name in enumerate(("selection", "fantasy", "evaluation"))}
        search._score_pool(proposal, (objective, objective), risk, set(proposal.pool_designs[:8]),
                           rngs, [1.5, 1.5], replace(_config(), kg_numeric_rule=rule), .05)
    assert "set_scoring" not in received[0] and "terminal_selector" not in received[0]
    assert received[1]["set_scoring"] == "explicit"
    assert received[1]["terminal_selector"] is greedy_terminal_selection_active


def test_terminal_shortlist_reuses_the_kg_selection_paths(monkeypatch):
    x = np.linspace(0., 1., 16)[:, None]
    proposal = CandidateProposal(tuple((i,) for i in range(16)), x, np.arange(8, 16), (8,), {})
    objective = SimpleNamespace(predict=lambda x: {
        "mean": x[:, 0], "covariance": .01 * np.eye(len(x)),
        "noise_variance": np.full(len(x), .0025)})
    risk = SimpleNamespace(predict=lambda x, **kwargs: {
        "probability": np.full(len(x), .01), "latent_mean": np.full(len(x), -3.),
        "covariance": .1 * np.eye(len(x))})
    config = replace(_config(), total_calls=5000, validation_replications=512,
                     selection_paths=8, shortlist_rule="terminal_support")
    received = []
    original = search.conditional_path_kg

    def capture(**kwargs):
        result = original(**kwargs)
        received.append((kwargs, result["baseline_indices"]))
        return result

    monkeypatch.setattr(search, "conditional_path_kg", capture)
    states = []
    for rule in ("baseline", "terminal_support"):
        rngs = {name: np.random.default_rng(i) for i, name in
                enumerate(("selection", "fantasy", "evaluation"))}
        _, score = search._score_pool(
            proposal, (objective, objective), risk, set(proposal.pool_designs[:8]),
            rngs, [1.5, 1.5], replace(config, shortlist_rule=rule), .05)
        states.append(json.dumps(rngs["selection"].bit_generator.state, sort_keys=True))
        if rule == "terminal_support":
            assert received[-1][0]["selection_draws"]["base_objectives"].shape == (8, 16, 2)
            assert sorted(score["terminal_support"]["indices"]) == sorted(received[-1][1])
    assert states[0] == states[1]


def test_periodic_lcb_uses_full_new_pool_rotates_objectives_and_ties_by_index():
    proposal = CandidateProposal(tuple((i,) for i in range(20)),
                                 np.linspace(0., 1., 20)[:, None], np.arange(2, 20), (2,), {})
    first = np.arange(20, dtype=float) / 10
    second = np.full(20, .9)
    second[16], second[17], second[18] = .25, .5, -5.
    second_variance = np.zeros(20)
    second_variance[17] = .25 ** 2

    def model(means, variances):
        def predict(x):
            indices = np.rint(x[:, 0] * 19).astype(int)
            return {"mean": means[indices], "latent_variance": variances[indices]}
        return SimpleNamespace(predict=predict)

    objectives = (model(first, np.zeros(20)), model(second, second_variance))
    winner, evidence = search._periodic_lcb_action(proposal, objectives, 4)
    assert winner == 16 and evidence["primary_objective"] == 1
    assert evidence["new_pool_designs"] == 18 and evidence["top_count"] == 16
    assert 18 not in [row["pool_index"] for row in evidence["top_primary"]]
    assert evidence["selected_objective_lcb"] == pytest.approx([1.6, .25])
    winner, evidence = search._periodic_lcb_action(proposal, objectives, 8)
    assert winner == 2 and evidence["primary_objective"] == 2
    proposal.new_indices = np.arange(2, 10)
    winner, evidence = search._periodic_lcb_action(proposal, objectives, 4)
    assert evidence["new_pool_designs"] == evidence["top_count"] == 8
    assert winner == 2


def test_risk_aware_periodic_lcb_filters_new_pool_before_objective_ranking():
    proposal = CandidateProposal(tuple((i,) for i in range(20)),
                                 np.linspace(0., 1., 20)[:, None], np.arange(2, 20), (2,), {})
    first = np.arange(20, dtype=float) / 10
    second = np.full(20, .9)
    second[16], second[18], second[19] = .25, -5., .1

    def objective(means):
        return SimpleNamespace(predict=lambda x: {
            "mean": means[np.rint(x[:, 0] * 19).astype(int)],
            "latent_variance": np.zeros(len(x))})

    objectives = (objective(first), objective(second))
    means = np.full(20, -3.)
    means[[16, 18]] = 0.
    variance = np.full(20, .04)

    def predict(x):
        indices = np.rint(x[:, 0] * 19).astype(int)
        return {"latent_mean": means[indices], "latent_variance": variance[indices],
                "probability": search.ndtr(means[indices] / np.sqrt(1. + variance[indices]))}

    risk = SimpleNamespace(predict=predict)
    assert search._periodic_lcb_action(proposal, objectives, 4)[0] == 16
    winner, evidence = search._risk_aware_periodic_lcb_action(
        proposal, objectives, risk, 4, .05, original_index=0)
    assert winner == 19
    assert evidence["new_pool_designs"] == 18 and evidence["eligible_new_designs"] == 16
    assert evidence["risk_screen_fallback"] is False
    assert evidence["selected_risk_feasibility_probability"] > .5
    assert evidence["selected_predicted_violation_probability"] == pytest.approx(
        search.ndtr(-3. / np.sqrt(1.04)))
    assert 16 not in [row["pool_index"] for row in evidence["top_primary"]]


def test_risk_aware_periodic_lcb_preserves_original_action_when_none_eligible():
    proposal = CandidateProposal(tuple((i,) for i in range(5)),
                                 np.linspace(0., 1., 5)[:, None], np.arange(2, 5), (2,), {})
    risk = SimpleNamespace(predict=lambda x: {
        "latent_mean": np.zeros(len(x)), "latent_variance": np.zeros(len(x)),
        "probability": np.full(len(x), .5)})
    winner, evidence = search._risk_aware_periodic_lcb_action(
        proposal, (), risk, 8, .05, original_index=1)
    assert winner == 1 and evidence["risk_screen_fallback"] is True
    assert evidence["eligible_new_designs"] == 0 and evidence["top_count"] == 0
    assert evidence["selected_risk_feasibility_probability"] == 0.
    threshold = search.ndtri(.05)
    assert search._posterior_risk_feasibility(
        {"latent_mean": np.array([threshold, threshold + .01, threshold - .01]),
         "latent_variance": np.zeros(3)}, .05).tolist() == [1., 0., 1.]


def test_periodic_lcb_only_at_fourth_decision_and_resumes(output_root, monkeypatch):
    spec = DiscreteProblemSpec(DiscreteDomain((range(101),) * 2), .05)
    config = replace(_config(), action_allocation_rule="periodic_lcb_c16")
    calls, offered = [], []

    def scorer(proposal, objectives, risk, observed, rngs, reference, config, alpha):
        fresh = [i for i, point in enumerate(proposal.pool_designs) if point not in observed][:8]
        return 0, {"acquisition": "knowledge_gradient", "kg_selected_design": proposal.pool_designs[0],
                   "actions": [{"action_index": i, "type": "new", "design": proposal.pool_designs[i]}
                               for i in fresh]}

    def offer(proposal, objectives, learning_step):
        offered.append(learning_step)
        winner = int(proposal.new_indices[-1])
        return winner, {"primary_objective": 1, "new_pool_designs": len(proposal.new_indices),
                        "top_count": 16, "selected_design": proposal.pool_designs[winner]}

    monkeypatch.setattr(search, "_periodic_lcb_action", offer)

    def run(path, steps, resume=False):
        return search.run_sequential_kg(spec, _factory(calls), [1.5, 1.5], path,
                                        config=config, seed=90217, max_new_learning_calls=steps,
                                        resume=resume, action_scorer=scorer)

    single, continued = output_root / "allocation_single", output_root / "allocation_continued"
    run(single, 4)
    run(continued, 2)
    run(continued, 2, resume=True)
    assert offered == [4, 4]
    for directory in (single, continued):
        scores = [row for row in _events(directory) if row["event"] == "action_scores"]
        assert [row["acquisition"] for row in scores] == [
            "knowledge_gradient", "knowledge_gradient", "knowledge_gradient",
            "periodic_lcb_c16"]
        assert scores[-1]["periodic_lcb_allocation"]["action_changed"] is True
        assert scores[-1]["periodic_lcb_allocation"]["original_kg_design"] != scores[-1]["selected_design"]
        assert scores[-1]["selected_design"] not in [row["design"] for row in scores[-1]["actions"]]
    for kind in ("decision", "responses", "action_scores"):
        assert [row for row in _events(single) if row["event"] == kind] == [
            row for row in _events(continued) if row["event"] == kind]
    with pytest.raises(ValueError, match="original configuration"):
        search.run_sequential_kg(spec, _factory(calls), [1.5, 1.5], continued,
                                 config=_config(), seed=90217, max_new_learning_calls=0,
                                 resume=True, action_scorer=scorer)
