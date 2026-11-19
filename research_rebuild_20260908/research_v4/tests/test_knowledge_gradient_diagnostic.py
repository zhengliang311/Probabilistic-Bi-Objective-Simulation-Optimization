from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.stats import binom

from research_v4 import diagnose_knowledge_gradient as diagnostic
from research_v4 import knowledge_gradient
from research_v4.fixed_search import write_json


class ToyModel:
    def __init__(self, coordinate=0, risk=False):
        self.coordinate, self.risk = coordinate, risk

    def predict(self, x, **kwargs):
        mean = np.full(len(x), -1.65) if self.risk else x[:, self.coordinate]
        return {"mean": mean, "latent_mean": mean, "probability": np.full(len(x), .05),
                "latent_variance": np.full(len(x), .4), "noise_variance": np.full(len(x), .02),
                "covariance": .4 * np.eye(len(x))}


def test_learning_reconstruction_stops_before_validation_and_uses_white_list(monkeypatch):
    source = Path(__file__).resolve().parents[2] / "outputs" / (
        "kg_reconstruction_test_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    source.mkdir()
    metadata = dict(problem="RZDT1", model="isotropic", seed=1)
    write_json(source / "protocol.json", {"config": {"ard": False}, "domain_levels": [[0, 1]],
               "reference": [2., 2.], "metadata": metadata})
    write_json(source / "selection.json", {"learning_calls": 4, "pool_designs": [[0], [1]],
               "designs": "unused selected set"})
    objective_diagnostics = dict(converged=True, feature_variance=1., residual_variance=1.,
                                residual_lengthscale=1., output_offset=1., output_scale=1.,
                                pooled_within_noise_variance=1.)
    risk_diagnostics = dict(converged=True, selected_feature_amplitude=1.,
                           selected_lengthscale=1., training_observations=4)
    import json
    events = [
        {"event": "responses", "phase": "initialization", "design": [0],
         "values": [[0., 1., -1.], [2., 3., -1.]]},
        {"event": "responses", "phase": "learning", "design": [1],
         "values": [[4., 5., -1.], [6., 7., 1.]]},
        {"event": "responses", "phase": "other", "design": [0], "values": [[99., 99., 1.]]},
        {"event": "fit", "full_objective_refit": True,
         "objectives": [objective_diagnostics, objective_diagnostics], "risk": risk_diagnostics},
        {"event": "terminal_candidates"},
    ]
    (source / "events.jsonl").write_text("\n".join(json.dumps(row) for row in events)
                                        + "\nPOSTVALIDATION_CONTENT_MUST_NOT_BE_PARSED", encoding="utf-8")
    fitted = []

    def fit_objective(x, counts, means, sse, **kwargs):
        fitted.append(means.copy())
        np.testing.assert_array_equal(counts, [2, 2])
        np.testing.assert_array_equal(sse, [2., 2.])
        model = ToyModel()
        model.diagnostics = objective_diagnostics
        return model

    def fit_risk(x, counts, violations, **kwargs):
        np.testing.assert_array_equal(violations, [0, 1])
        model = ToyModel(risk=True)
        model.diagnostics = risk_diagnostics
        return model

    monkeypatch.setattr(diagnostic, "fit_objective", fit_objective)
    monkeypatch.setattr(diagnostic, "fit_risk", fit_risk)
    state = diagnostic.reconstruct(source)
    np.testing.assert_array_equal(fitted, [[1., 5.], [2., 6.]])
    assert state["learning_calls"] == 4
    assert state["observed"] == {(0,), (1,)}


def test_action_selection_is_fixed_balanced_and_geometry_fills_duplicates():
    x = np.column_stack((np.arange(32) / 31, (np.arange(32) % 4) / 3))
    means = np.zeros((32, 2))
    observed = np.arange(32) < 16
    actions = diagnostic.choose_actions(x, means, np.full(32, .05), observed)
    assert len(actions) == len({action["action_index"] for action in actions}) == 16
    assert [action["type"] for action in actions] == ["new"] * 8 + ["repeat"] * 8
    for group in (actions[:8], actions[8:]):
        assert sum(action["selection_reason"] == "geometric_maximin" for action in group) == 7
    assert actions == diagnostic.choose_actions(x, means, np.full(32, .05), observed)


def test_terminal_support_uses_validation_retention_and_fixed_set_leave_one_out():
    points = np.asarray([[[.2, .8], [.8, .2], [.95, .95]]] * 2)
    risks = np.asarray([[0., 0., 0.], [0., .04, 0.]])
    answer = diagnostic.terminal_leave_one_out_support(points, risks, [1., 1.], max_selected=2)
    assert answer["indices"] == [0, 1]
    assert answer["validation_cutoff"] == 15
    mean_retention = (1. + binom.cdf(15, 512, .04)) / 2.
    np.testing.assert_allclose(answer["utility"], .16 + .12 * mean_retention)
    np.testing.assert_allclose(answer["contributions"][0], .16 - .04 * mean_retention)
    np.testing.assert_allclose(answer["contributions"][1], .12 * mean_retention)


def test_terminal_support_replaces_only_last_geometric_slot_of_each_type():
    x = np.column_stack((np.arange(32) / 31, (np.arange(32) % 4) / 3))
    means = np.zeros((32, 2))
    observed = np.arange(32) < 16
    probabilities = np.full(32, .05)
    original = diagnostic.choose_actions(x, means, probabilities, observed)
    missing_repeat = [index for index in range(16)
                      if index not in {row["action_index"] for row in original[8:]}]
    missing_new = [index for index in range(16, 32)
                   if index not in {row["action_index"] for row in original[:8]}]
    support = {"indices": [missing_repeat[0], missing_repeat[1], missing_new[0], missing_new[1]],
               "contributions": {missing_repeat[0]: 1., missing_repeat[1]: 2.,
                                 missing_new[0]: 3., missing_new[1]: 4.}}
    actions = diagnostic.choose_actions(x, means, probabilities, observed, terminal_support=support)
    assert actions[:7] == original[:7]
    assert actions[8:15] == original[8:15]
    assert [row["action_index"] for row in (actions[7], actions[15])] == [missing_new[1], missing_repeat[1]]
    assert actions[7]["selection_reason"] == actions[15]["selection_reason"] == "terminal_leave_one_out"
    assert len({row["action_index"] for row in actions}) == 16
    only_repeat = {"indices": [original[8]["action_index"], missing_repeat[0]],
                   "contributions": {original[8]["action_index"]: 99., missing_repeat[0]: 1.}}
    actions = diagnostic.choose_actions(x, means, probabilities, observed, terminal_support=only_repeat)
    assert actions[:8] == original[:8]
    assert actions[15]["action_index"] == missing_repeat[0]
    tied_new = {"indices": missing_new[:2],
                "contributions": {missing_new[0]: 1., missing_new[1]: 1.}}
    actions = diagnostic.choose_actions(x, means, probabilities, observed, terminal_support=tied_new)
    assert actions[7]["action_index"] == min(missing_new[:2])
    assert actions[8:] == original[8:]


def test_two_integrations_and_continuous_fantasies_preserve_inner_particles(monkeypatch):
    x = np.column_stack((np.arange(32) / 31, (np.arange(32) % 4) / 3))
    pool = tuple((i, i % 4) for i in range(32))
    state = dict(source="synthetic_state", metadata=dict(problem="RZDT1", model="isotropic", seed=1),
                 reference=[2., 2.], pool=pool, normalized=x, observed=set(pool[:16]),
                 objectives=(ToyModel(0), ToyModel(1)), risk=ToyModel(risk=True),
                 learning_calls=128, learning_designs=16, fit_seconds=0.)
    inputs = []

    def fake_kg(objectives, probabilities, noise, actions, reference, rng, **kwargs):
        np.testing.assert_array_equal(noise, np.full((32, 2), .02))
        assert objectives.shape == (7, 32, 2)
        assert probabilities.shape == (7, 32)
        assert len(actions) == 16
        assert kwargs["max_selected"] == 8
        assert kwargs["n_validation"] == 512
        external = kwargs.get("fantasy_observations")
        if external is not None:
            assert external.shape == (3, 16, 3)
            assert set(np.unique(external[..., 2])).issubset({0., 1.})
        inputs.append((objectives.copy(), probabilities.copy(), actions.copy(), external))
        entries = []
        for index in actions:
            value = float(index) / 100
            entries.append(dict(action_index=int(index), kg=value, kg_control_variate=-value,
                                kg_standard_error=.01, decision_gain_standard_error=.02,
                                posterior_utilities=[1 + value] * 3,
                                incumbent_posterior_utilities=[1 + 2 * value] * 3,
                                decision_gains=[-value] * 3, ess=[2., 3., 4.],
                                max_particle_weight=[.4] * 3,
                                generating_particle_weight=None if external is not None else [.3] * 3,
                                seconds=.01))
        return dict(actions=entries, total_seconds=.1, baseline_seconds=.01,
                    baseline_utility=1., baseline_indices=list(actions[:8]), validation_cutoff=13)

    monkeypatch.setattr(knowledge_gradient, "finite_particle_kg", fake_kg)
    particle = diagnostic.calculate_state(state, n_particles=7, n_fantasies=3)
    outer_draws = []
    real_draw = diagnostic.draw_joint

    def capture_outer(*args, **kwargs):
        draws = real_draw(*args, **kwargs)
        if len(args[1]) == 16:
            outer_draws.append(draws.copy())
        return draws

    monkeypatch.setattr(diagnostic, "draw_joint", capture_outer)
    continuous = diagnostic.calculate_state(state, n_particles=7, n_fantasies=3, fantasy_source="continuous")
    assert len(particle["calculations"]) == len(continuous["calculations"]) == 2
    for repeat in range(2):
        for field in range(3):
            np.testing.assert_array_equal(inputs[repeat][field], inputs[repeat + 2][field])
    assert not np.array_equal(inputs[0][0], inputs[1][0])
    assert inputs[0][3] is None and inputs[2][3] is not None
    for repeat in range(2):
        external = inputs[repeat + 2][3]
        latent = np.stack(outer_draws[3 * repeat:3 * repeat + 2], axis=2)
        innovations = (external[..., :2] - latent) / np.sqrt(.02)
        np.testing.assert_allclose(innovations, np.repeat(innovations[:, :1], 16, axis=1), atol=1e-14)
        risk_order = np.argsort(outer_draws[3 * repeat + 2], axis=1)
        ordered_events = np.take_along_axis(external[..., 2], risk_order, axis=1)
        assert np.all(np.diff(ordered_events, axis=1) >= 0)
    assert particle["stability"]["raw"]["spearman"] == 1.
    for action in particle["actions"]:
        np.testing.assert_allclose(action["latent_to_noise_variance_ratio"], [20., 20.])
    assert all(action["generating_particle_weight_mean"] is None
               for calc in continuous["calculations"] for action in calc["actions_ranked"])
