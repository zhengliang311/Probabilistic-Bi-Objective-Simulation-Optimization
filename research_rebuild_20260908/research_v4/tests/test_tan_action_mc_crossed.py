"""Focused checks of explicit crossed Monte Carlo paths and saved-state parity."""

import numpy as np
import pytest
from types import SimpleNamespace
from io import BytesIO

from research_v4 import diagnose_tan_action_mc_crossed as crossed
from research_v4.conditional_knowledge_gradient import _draw_paths
from research_v4.g0_continuous_kg_pilot import (
    continuous_path_kg, evaluate_continuous_sets,
)


def _toy():
    means = np.asarray([[.5, .5], [.55, .55]])
    covariance = np.asarray([np.eye(2)*.25, np.eye(2)*.25])
    return {
        "objective_means": means,
        "objective_covariances": covariance,
        "noise_variances": np.full((2, 2), .05),
        "risk_mean": np.full(2, -4.),
        "risk_covariance": np.eye(2)*.04,
        "action_indices": np.asarray([1, 0]),
        "reference": (2., 2.),
    }


def _explicit_draws(parameters, selection_seed, fantasy_seed, evaluation_seed):
    n_select, n_fantasy, n_evaluate = 8, 2, 16
    s_rng = np.random.default_rng(selection_seed)
    f_rng = np.random.default_rng(fantasy_seed)
    e_rng = np.random.default_rng(evaluation_seed)
    means = parameters["objective_means"]
    covariance = parameters["objective_covariances"]

    def joint(rng, count):
        return {
            "base_objectives": np.stack([
                _draw_paths(means[:, j], covariance[j], rng, count)
                for j in range(2)], axis=2),
            "base_risk": _draw_paths(
                parameters["risk_mean"], parameters["risk_covariance"],
                rng, count),
            "objective_auxiliary": rng.standard_normal((count, 2)),
            "risk_auxiliary": rng.standard_normal(count),
        }

    selection = joint(s_rng, n_select)
    fantasy = {
        "objective_normals": f_rng.standard_normal((n_fantasy, 2)),
        "risk_normals": f_rng.standard_normal(n_fantasy),
    }
    evaluation = joint(e_rng, n_evaluate)
    return selection, fantasy, evaluation


def _select(parameters, selection_draws, fantasy_draws):
    return continuous_path_kg(
        **parameters, selection_rng=None, fantasy_rng=None, sigma=1.,
        n_paths=8, n_fantasies=2, max_selected=1, n_validation=512,
        selection_draws=selection_draws, fantasy_draws=fantasy_draws)


def _evaluate(parameters, saved, evaluation_draws):
    for row in saved["actions"]:
        row["type"] = "new" if row["action_index"] else "repeat"
    return evaluate_continuous_sets(
        **parameters, saved=saved, rng=None, sigma=1., n_paths=16,
        max_selected=1, n_validation=512,
        evaluation_draws=evaluation_draws, return_path_gains=True)


def test_explicit_fantasy_and_evaluation_paths_preserve_default_calculation():
    parameters = _toy()
    selected, fantasy, evaluation = _explicit_draws(parameters, 11, 12, 13)
    explicit = _select(parameters, selected, fantasy)
    default = continuous_path_kg(
        **parameters, selection_rng=np.random.default_rng(11),
        fantasy_rng=np.random.default_rng(12), sigma=1.,
        n_paths=8, n_fantasies=2, max_selected=1, n_validation=512)
    assert explicit == default
    assert explicit["baseline_utility"] > 0.

    for saved in (explicit, default):
        for row in saved["actions"]:
            row["type"] = "new" if row["action_index"] else "repeat"
    explicit_eval = _evaluate(parameters, explicit, evaluation)
    default_eval = evaluate_continuous_sets(
        **parameters, saved=default, rng=np.random.default_rng(13),
        sigma=1., n_paths=16, max_selected=1, n_validation=512)
    paths = explicit_eval.pop("paired_paths_by_action")
    assert explicit_eval == default_eval
    assert list(paths) == [1, 0]
    assert any(np.any(np.asarray(path) != 0.) for path in paths.values())
    for row in explicit_eval["actions"]:
        assert paths[row["action_index"]].mean() == pytest.approx(row["paired_gain"])


def test_one_role_changes_without_shifting_other_under_conditional_branches():
    parameters = _toy()
    s0, f0, e0 = _explicit_draws(parameters, 21, 31, 41)
    s1, f1, e1 = _explicit_draws(parameters, 22, 32, 42)
    selected_000 = _select(parameters, s0, f0)
    selected_010 = _select(parameters, s0, f1)
    selected_100 = _select(parameters, s1, f0)
    assert (selected_000["baseline_indices"], selected_000["baseline_utility"]) == (
        selected_010["baseline_indices"], selected_010["baseline_utility"])
    for a, b in zip(selected_000["actions"], selected_100["actions"]):
        assert a["action_index"] == b["action_index"]
        np.testing.assert_array_equal(
            a["fantasy_objective_observations"],
            b["fantasy_objective_observations"])
        np.testing.assert_array_equal(
            a["fantasy_g_observations"], b["fantasy_g_observations"])
    for key in e0:
        assert not np.array_equal(e0[key], e1[key])
    evaluated_000 = _evaluate(parameters, selected_000, e0)
    evaluated_010 = _evaluate(parameters, selected_010, e0)
    evaluated_100 = _evaluate(parameters, selected_100, e0)
    assert {row["action_index"] for row in evaluated_000["actions"]} == {0, 1}
    assert {row["action_index"] for row in evaluated_010["actions"]} == {0, 1}
    assert {row["action_index"] for row in evaluated_100["actions"]} == {0, 1}
    for result in (evaluated_000, evaluated_010, evaluated_100):
        assert [len(result["paired_paths_by_action"][i]) for i in (1, 0)] == [16, 16]


def test_score_cell_reuses_same_arrays_by_role_and_action_index(monkeypatch):
    parameters = _toy()
    s0, f0, e0 = _explicit_draws(parameters, 21, 31, 41)
    s1, f1, e1 = _explicit_draws(parameters, 22, 32, 42)
    e0_before = {key: value.copy() for key, value in e0.items()}
    draws = {"S0": s0, "S1": s1, "F0": f0, "F1": f1, "E0": e0, "E1": e1}
    state = {
        "parameters": parameters,
        "terminal": {"max_selected": 1, "n_validation": 512,
                     "alpha": .05, "delta": .05},
        "labels": {1: "new", 0: "repeat"},
        "sigma": 1., "pool": [[0], [1]],
        "observed_designs": {(0,)},
        "proposal": SimpleNamespace(
            pool_designs=[(0,), (1,)], selected_design=(0,)),
    }
    monkeypatch.setattr(crossed, "N_SELECTION", 8)
    monkeypatch.setattr(crossed, "N_FANTASIES", 2)
    monkeypatch.setattr(crossed, "N_EVALUATION", 16)
    actual_selection = crossed.continuous_path_kg
    actual_evaluation = crossed.evaluate_continuous_sets
    passed = []

    def select(**kwargs):
        passed.append(("S", kwargs["selection_draws"], kwargs["fantasy_draws"]))
        assert kwargs["selection_rng"] is None
        assert kwargs["fantasy_rng"] is None
        return actual_selection(**kwargs)

    def evaluate(**kwargs):
        passed.append(("E", kwargs["evaluation_draws"],
                       tuple(map(int, kwargs["action_indices"]))))
        assert kwargs["rng"] is None
        return actual_evaluation(**kwargs)

    monkeypatch.setattr(crossed, "continuous_path_kg", select)
    monkeypatch.setattr(crossed, "evaluate_continuous_sets", evaluate)
    cells = {}
    for s, f, e in (("S0", "F0", "E0"), ("S0", "F0", "E1"),
                    ("S0", "F1", "E0"), ("S1", "F0", "E0")):
        cells[f"{s}{f}{e}"] = crossed.score_cell(state, "B", s, f, e, draws)
    repeated_summary, repeated_gains = crossed.score_cell(
        state, "B", "S0", "F0", "E0", draws)
    assert passed[0][1] is passed[2][1] is passed[4][1] is s0
    assert passed[0][2] is passed[2][2] is passed[6][2] is f0
    assert passed[1][1] is passed[5][1] is passed[7][1] is e0
    assert all(row[2] == (1, 0) for row in passed if row[0] == "E")
    summary_000, gains_000 = cells["S0F0E0"]
    summary_001, _ = cells["S0F0E1"]
    summary_010, _ = cells["S0F1E0"]
    summary_100, _ = cells["S1F0E0"]
    assert summary_000["selection"] == summary_001["selection"]
    assert summary_000["selection"]["baseline_indices"] == (
        summary_010["selection"]["baseline_indices"])
    assert summary_000["selection"]["baseline_utility"] == (
        summary_010["selection"]["baseline_utility"])
    for a, b in zip(summary_000["selection"]["actions"],
                    summary_100["selection"]["actions"]):
        assert a["fantasy_objective_observations"] == b["fantasy_objective_observations"]
        assert a["fantasy_g_observations"] == b["fantasy_g_observations"]
        assert "greedy_indices" in a and "selected_indices" in a and "used_incumbent" in a
    assert gains_000.shape == (2, 16)
    assert summary_000["action_indices_in_path_file_order"] == [1, 0]
    np.testing.assert_array_equal(gains_000, repeated_gains)
    assert summary_000["independent_action_scores"] == (
        repeated_summary["independent_action_scores"])
    for key in e0:
        np.testing.assert_array_equal(e0[key], e0_before[key])


def test_saved_path_file_must_match_scores_and_action_indices(monkeypatch):
    monkeypatch.setattr(crossed, "N_EVALUATION", 3)
    cell = "S0F0E0"
    indices = np.arange(16)
    gains = np.repeat(np.arange(16, dtype=float)[:, None], 3, axis=1)
    settings = {"selection_paths": 512}
    path = BytesIO()
    path.name = f"{cell}_paired_paths.npz"
    np.savez_compressed(path, action_indices=indices, paired_gains=gains)
    saved = {
        "cell": cell, "allocation": "B",
        "action_indices_in_path_file_order": indices.tolist(),
        "numerical_settings": settings, "paired_paths_file": path.name,
        "role_streams": {"S0": crossed.ROLE_STREAMS["S0"],
                         "F0": crossed.ROLE_STREAMS["F0"],
                         "E0": crossed.ROLE_STREAMS["E0"]},
        "independent_action_scores": [
            {"action_index": int(i), "paired_gain": float(i),
             "paired_gain_standard_error": 0.} for i in indices],
    }
    path.seek(0)
    crossed._check_saved_cell(saved, path, cell, "B", indices, settings)
    saved["independent_action_scores"][7]["paired_gain"] += 1.
    path.seek(0)
    with pytest.raises(ValueError, match="path summary"):
        crossed._check_saved_cell(saved, path, cell, "B", indices, settings)


def test_explicit_draw_shapes_are_checked():
    parameters = _toy()
    s, f, e = _explicit_draws(parameters, 51, 52, 53)
    wrong_f = {**f, "risk_normals": f["risk_normals"][:1]}
    with pytest.raises(ValueError, match="fantasy draws"):
        _select(parameters, s, wrong_f)
    selected = _select(parameters, s, f)
    wrong_e = {**e, "risk_auxiliary": e["risk_auxiliary"][:1]}
    with pytest.raises(ValueError, match="evaluation draws"):
        _evaluate(parameters, selected, wrong_e)


@pytest.mark.skipif(
    not (crossed.SOURCE_ROOT / "completion.json").exists(),
    reason="saved 2112-response development experiment is absent")
def test_saved_B160_rebuilds_identical_candidate_pool():
    state = crossed.prepare_state(crossed.SOURCE_ROOT, "B")
    assert state["pool"] == state["original"]["candidate_pool"]
    assert len(state["labels"]) == 16
